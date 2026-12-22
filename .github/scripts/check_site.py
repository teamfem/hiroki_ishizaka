"""Check public HTML, assets and sitemap from the repository root (Python 3.11+)."""
import argparse
import datetime as dt
from collections import defaultdict
from html.parser import HTMLParser
from pathlib import Path
import re
import sys
from urllib.parse import unquote, urljoin, urlsplit, urldefrag
import xml.etree.ElementTree as ET

BASE = 'https://teamfem.github.io/hiroki_ishizaka/'
NS = '{http://www.sitemaps.org/schemas/sitemap/0.9}'
HOME = Path('index.html')
CSS_URL = re.compile(r"""(?:url\(\s*|@import\s+)['"]?([^'"\s)]+)""", re.I)
FETCH = re.compile(r"""fetch\(\s*['"]([^'"]+)['"]""")


def location(url):
    """Map only this Pages project, retaining exact file and directory names."""
    parsed = urlsplit(url)
    if parsed.scheme not in ('https', 'http') or parsed.netloc.lower() != urlsplit(BASE).netloc:
        return None
    prefix = urlsplit(BASE).path
    path = unquote(parsed.path, errors='strict')
    if not path.startswith(prefix) or '\\' in path or '//' in path:
        raise ValueError('outside the Pages project')
    rel = path[len(prefix):]
    if any(part.startswith('.') for part in rel.split('/')):
        raise ValueError('hidden file or invalid path')
    file = Path(rel)
    if path.endswith('/') or file.is_dir():
        file /= 'index.html'
    if not file.resolve().is_relative_to(Path.cwd()):
        raise ValueError('outside the working directory')
    return file


def address(file):
    path = file.as_posix()
    return BASE + (path[:-10] if file.name == 'index.html' else path)


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.path = path
        self.base = address(path)
        self.refs = []
        self.ids = {}
        self.names = set()
        self.duplicates = []
        self.article = False
        self.canonical = None
        self.excluded = path == Path('404.html')
        self.in_style = self.in_script = False
        text = path.read_text(encoding='utf-8')
        if path.suffix == '.css':
            self.css(text)
        else:
            self.feed(text)
            self.close()

    def ref(self, kind, raw, offset=0):
        self.refs.append((self.getpos()[0] + offset, kind, (raw or '').strip()))

    def css(self, text):
        text = re.sub(r'/\*.*?\*/', lambda m: '\n' * m[0].count('\n'), text, flags=re.S)
        for m in CSS_URL.finditer(text):
            if not m[1].startswith('#'):
                self.ref('css', m[1], text.count('\n', 0, m.start()))

    def handle_starttag(self, tag, attrs):
        a = {k: v or '' for k, v in attrs}
        if a.get('id'):
            if a['id'] in self.ids:
                self.duplicates.append((self.getpos()[0], a['id']))
            self.ids[a['id']] = self.getpos()[0]
        if 'section-in' in a.get('class', '').split():
            self.article = True
        if tag == 'base' and a.get('href'):
            self.base = urljoin(address(self.path), a['href'])
            return
        if tag == 'a' and a.get('name'):
            self.names.add(a['name'])
        if tag == 'link' and 'canonical' in a.get('rel', '').lower().split():
            self.canonical = a.get('href')
        if tag == 'meta':
            content = a.get('content', '')
            if a.get('name', '').lower() in ('robots', 'googlebot') and re.search(r'\b(noindex|none)\b', content, re.I):
                self.excluded = True
            if a.get('http-equiv', '').lower() == 'refresh':
                self.excluded = True
                match = re.search(r'url\s*=\s*(.+)', content, re.I)
                self.ref('refresh', match[1].strip(" '\"") if match else '')
            if (a.get('property') in ('og:url', 'og:image', 'og:video')
                    or a.get('name') == 'twitter:image'):
                self.ref('meta', content)
        for key in ('href', 'src', 'poster', 'data-src', 'action', 'xlink:href'):
            if key in a:
                self.ref(tag, a[key])
        if tag == 'object' and 'data' in a:
            self.ref(tag, a['data'])
        if a.get('srcset') and 'data:' not in a['srcset']:
            for entry in a['srcset'].split(','):
                if entry.strip():
                    self.ref('srcset', entry.split()[0])
        if 'style' in a:
            self.css(a['style'])
        if tag == 'style':
            self.in_style = True
        if tag == 'script':
            self.in_script = True

    def handle_endtag(self, tag):
        if tag == 'style':
            self.in_style = False
        if tag == 'script':
            self.in_script = False

    def handle_data(self, data):
        if self.in_style:
            self.css(data)
        if self.in_script:
            for m in FETCH.finditer(data):
                self.ref('fetch', m[1], data.count('\n', 0, m.start()))


def read_map(errors):
    path = Path('sitemap.xml')
    listed = set()
    try:
        root = ET.parse(path).getroot()
        if root.tag != NS + 'urlset' or not len(root):
            raise ValueError('invalid or empty urlset')
    except (ET.ParseError, OSError, ValueError) as exc:
        errors.append(f'{path}: {exc}')
        return listed
    for i, row in enumerate(root, 1):
        url = (row.findtext(NS + 'loc') or '').strip()
        try:
            if row.tag != NS + 'url' or len(row.findall(NS + 'loc')) != 1 or not url.startswith(BASE):
                raise ValueError('invalid loc')
            file = location(url)
            if unquote(url) != address(file):
                raise ValueError('noncanonical sitemap URL')
            if file in listed:
                raise ValueError('duplicate URL')
            if not file.is_file():
                raise ValueError('listed file missing')
            listed.add(file)
            date = row.findtext(NS + 'lastmod')
            if not date or dt.date.fromisoformat(date).isoformat() != date:
                raise ValueError('invalid lastmod')
        except ValueError as exc:
            errors.append(f'{path} entry {i}: {url} ({exc})')
    return listed


def series_links(pages):
    """Mirror the series links built by js/utility.js on legacy blog posts."""
    script = Path('js/utility.js')
    if not script.is_file():
        return
    source = script.read_text(encoding='utf-8')
    rules = re.findall(r"anchor:'([^']+)',max:([0-9]+),prefix:'([^']+)',pad:([0-9]+)", source)
    for path, page in pages.items():
        if path.parent != Path('blog/posts') or not page.article:
            continue
        if not any(tag == 'script' and raw.endswith('/utility.js') for _, tag, raw in page.refs):
            continue
        for anchor, limit, prefix, width in rules:
            if path.stem.startswith(prefix) and path.stem[len(prefix):].isdigit():
                page.refs.append((1, 'a', anchor))
                n = int(path.stem[len(prefix):])
                for other in (n - 1, n + 1):
                    if 1 <= other <= int(limit):
                        page.refs.append((1, 'a', prefix + str(other).zfill(int(width)) + '.html'))


def audit():
    errors, warnings = [], []
    external, edges = defaultdict(list), defaultdict(set)
    pages = {}
    for pattern in ('*.html', '*.css'):
        for file in sorted(Path('.').rglob(pattern)):
            if any(p.startswith('.') or p == 'node_modules' for p in file.parts):
                continue
            if re.fullmatch(r'google[a-f0-9]+\.html', file.name, re.I) and file.read_bytes().startswith(b'google-site-verification:'):
                continue
            pages[file] = Page(file)
    series_links(pages)
    # Fetches of archived markup are resolved relative to the host document.
    for file, page in list(pages.items()):
        for _, kind, raw in page.refs:
            if kind == 'fetch' and raw.endswith('-details.txt'):
                target = location(urljoin(page.base, raw))
                if target and target.is_file():
                    archive = Page(target)
                    archive.base = page.base
                    pages[target] = archive
                    if target.name == 'research-details.txt':
                        common = page.ids.keys() & archive.ids.keys()
                        for name in common - {'top', 'menu', 'MathJax-script'}:
                            errors.append(f'{target}:{archive.ids[name]}: duplicate #{name} when loaded by {file}')
    for file, page in pages.items():
        for line, name in page.duplicates:
            errors.append(f'{file}:{line}: duplicate id {name}')
        for line, kind, raw in page.refs:
            where = f'{file}:{line}'
            try:
                if not raw or raw == '#':
                    raise ValueError('empty target')
                if file == Path('404.html') and not raw.startswith(('/', 'https://', '#', 'mailto:', 'data:')):
                    raise ValueError('404 page needs project-root URLs at every depth')
                url, fragment = urldefrag(urljoin(page.base, raw))
                parsed = urlsplit(url)
                if parsed.scheme in ('mailto', 'tel', 'data'):
                    continue
                if parsed.scheme not in ('http', 'https') or not parsed.hostname:
                    raise ValueError('invalid URL')
                target = location(url)
                if target is None:
                    external[url].append(where)
                    continue
                if not target.is_file():
                    raise ValueError('file missing')
                if kind in ('a', 'area', 'refresh', 'fetch'):
                    edges[file].add(target)
                if fragment and target.suffix == '.html':
                    name = unquote(fragment).split(':~:text=')[0]
                    dest = pages.get(target)
                    if name and name.lower() != 'top' and not (dest and (name in dest.ids or name in dest.names)):
                        raise ValueError(f'anchor missing in {target}')
                if kind == 'refresh' and target == file:
                    raise ValueError('redirect loop')
            except (ValueError, OSError) as exc:
                errors.append(f'{where}: {raw!r} ({exc})')

    reached, todo = set(), [HOME]
    while todo:
        file = todo.pop()
        if file not in reached:
            reached.add(file)
            todo.extend(edges[file] - reached)
    listed = read_map(errors)
    if HOME not in pages:
        errors.append('index.html is missing')
    eligible = set()
    for file, page in pages.items():
        if file.suffix != '.html' or page.excluded:
            continue
        if page.canonical and unquote(urldefrag(urljoin(page.base, page.canonical)).url) != address(file):
            errors.append(f'{file}: unexpected canonical URL {page.canonical}')
            continue
        eligible.add(file)
    for file in sorted(listed - eligible):
        errors.append(f'sitemap.xml: excluded or invalid page listed: {file}')
    for file in sorted(eligible - listed):
        if file in reached:
            errors.append(f'{file}: missing from sitemap.xml')
        else:
            warnings.append(f'{file}: unlinked and unlisted, check draft status')
    for file in sorted(listed - reached):
        errors.append(f'{file}: registered but unreachable from home')
    print(f'{len(eligible)} indexable pages, {len(listed)} sitemap URLs, '
          f'{sum(len(p.refs) for p in pages.values())} references, {len(external)} external URLs')
    return errors, warnings, external


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--external', action='store_true', help='also test public HTTP links')
    parser.add_argument('--since', help='only check external URLs in added lines since this commit')
    args = parser.parse_args()
    errors, warnings, external = audit()
    if args.external:
        from check_external import check
        check(external, errors, warnings, args.since)
    for kind, messages in [('warning', warnings), ('error', errors)]:
        for message in messages:
            safe = message.replace('%', '%25').replace('\r', '%0D').replace('\n', '%0A')
            print(f'::{kind}::{safe}')
    print(f'{len(errors)} error(s), {len(warnings)} warning(s)')
    return int(bool(errors))


if __name__ == '__main__':
    sys.exit(main())
