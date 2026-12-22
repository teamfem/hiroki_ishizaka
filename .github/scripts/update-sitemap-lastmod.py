"""Keep curated URLs and discover published pages linked from the blog index."""
import datetime as dt
from html.parser import HTMLParser
from pathlib import Path
import re
import subprocess
from urllib.parse import quote, unquote, urljoin, urlsplit
import xml.etree.ElementTree as ET

BASE = 'https://teamfem.github.io/hiroki_ishizaka/'
BLOG = BASE + 'blog/'
SITEMAP = Path('sitemap.xml')
NS = 'http://www.sitemaps.org/schemas/sitemap/0.9'
JST = dt.timezone(dt.timedelta(hours=9))


class Page(HTMLParser):
    def __init__(self, path: Path):
        super().__init__()
        self.links = []
        self.noindex = False
        self.canonical = None
        self.modified = None
        self.html = path.read_text(encoding='utf-8')
        self.feed(self.html)
        self.close()

    def handle_starttag(self, tag, attrs):
        a = {key: val or '' for key, val in attrs}
        if tag == 'a' and a.get('href'):
            self.links.append(a['href'])
        elif tag == 'link' and 'canonical' in a.get('rel', '').lower().split():
            self.canonical = a.get('href')
        elif tag == 'meta':
            content = a.get('content', '')
            if a.get('name', '').lower() in ('robots', 'googlebot'):
                if re.search(r'\b(noindex|none)\b', content, re.I):
                    self.noindex = True
            if a.get('http-equiv', '').lower() == 'refresh':
                self.noindex = True
            if a.get('property', '').lower() == 'article:modified_time':
                self.modified = content[:10]


def normalise(url: str) -> str:
    """Use one on-site URL per file, including directory index pages."""
    bare = urlsplit(url)._replace(query='', fragment='').geturl()
    if not bare.startswith(BASE):
        raise ValueError(f'Unexpected sitemap URL: {url}')
    rel = unquote(bare[len(BASE):], errors='strict')
    if '\\' in rel or any(part.startswith('.') for part in rel.split('/')):
        raise ValueError(f'Unexpected sitemap path: {url}')
    if rel.startswith('/') or '//' in rel:
        raise ValueError(f'Invalid sitemap path: {url}')
    if rel == 'index.html' or rel.endswith('/index.html'):
        rel = rel[:-len('index.html')]
    return BASE + quote(rel, safe="/-._~")


def is_canonical(url: str, canonical: str | None) -> bool:
    if not canonical:
        return True
    target = urljoin(url, canonical.strip())
    return target.startswith(BASE) and normalise(target) == url


def local_path(url: str) -> Path:
    rel = unquote(url[len(BASE):])
    path = Path(rel) / 'index.html' if url.endswith('/') else Path(rel)
    if not path.resolve().is_relative_to(Path.cwd()):
        raise ValueError(f'Outside the site: {url}')
    return path


def listed_pages() -> set[str]:
    urls = set()
    for link in Page(Path('blog/index.html')).links:
        absolute = urljoin(BLOG, link.strip())
        if not absolute.startswith(BLOG):
            continue
        url = normalise(absolute)
        if url != BLOG and url.endswith(('.html', '/')):
            urls.add(url)
    if not urls:
        raise ValueError('No published links found in blog/index.html')
    return urls


def modified_date(path: Path, page: Page) -> str:
    # Keep article dates independent of site-wide template edits.
    if path.parts[:2] == ('blog', 'posts'):
        match = re.search(r'"dateModified"\s*:\s*"(\d{4}-\d{2}-\d{2})(?:T|")', page.html, re.I)
        value = match[1] if match else page.modified
        if value:
            return dt.date.fromisoformat(value).isoformat()
    timestamp = subprocess.check_output(
        ['git', '--literal-pathspecs', 'log', '-1', '--format=%ct', '--', path.as_posix()],
        text=True,
    ).strip()
    if not timestamp:
        raise ValueError(f'No Git modification date for {path}')
    return dt.datetime.fromtimestamp(int(timestamp), JST).date().isoformat()


def read_urls(root: ET.Element) -> list[str]:
    if root.tag != f'{{{NS}}}urlset':
        raise ValueError('Invalid sitemap root or namespace')
    urls = []
    for entry in root.findall(f'{{{NS}}}url'):
        locs = entry.findall(f'{{{NS}}}loc')
        if len(locs) != 1 or not (locs[0].text or '').strip():
            raise ValueError('Each URL needs a single nonempty loc')
        urls.append(normalise(locs[0].text.strip()))
    if not urls:
        raise ValueError('Empty sitemap')
    return urls


def main():
    original = SITEMAP.read_bytes()
    previous = read_urls(ET.fromstring(original))
    listed = listed_pages()
    # Preserve existing order. A file uploaded for review is not a publication.
    candidates = dict.fromkeys(previous + sorted((listed | {BLOG}).difference(previous)))
    rows = {}
    for url in candidates:
        path = local_path(url)
        if not path.is_file():
            if url.startswith(BLOG) and url != BLOG and url not in listed:
                print('Removed deleted page:', url)
                continue
            raise FileNotFoundError(f'Missing file for {url}: {path}')
        page = Page(path)
        if page.noindex or not is_canonical(url, page.canonical):
            print('Skipping excluded or noncanonical page:', url)
            continue
        rows[url] = modified_date(path, page)

    if BLOG not in rows or not listed.intersection(rows):
        raise ValueError('No indexable blog pages found')
    root = ET.Element('urlset', xmlns=NS)
    for url, date in rows.items():
        entry = ET.SubElement(root, 'url')
        ET.SubElement(entry, 'loc').text = url
        ET.SubElement(entry, 'lastmod').text = date
    ET.indent(root, space='  ')
    data = ('<?xml version="1.0" encoding="UTF-8"?>\n' +
            ET.tostring(root, encoding='unicode').replace('  <url>', '\n  <url>') + '\n').encode()

    # Check the actual URL/date pairs before replacing the working file.
    parsed = ET.fromstring(data)
    dates = [dt.date.fromisoformat(d.text).isoformat()
             for d in parsed.findall(f'{{{NS}}}url/{{{NS}}}lastmod')]
    if read_urls(parsed) != list(rows) or dates != list(rows.values()):
        raise ValueError('Sitemap validation failed')
    if data != original:
        SITEMAP.write_bytes(data)
    print('SITEMAP_URLS', len(rows))
    print('LASTMOD_ENTRIES', len(dates))
    print('ADDED', len(rows.keys() - set(previous)), 'REMOVED', len(set(previous) - rows.keys()))


if __name__ == '__main__':
    main()
