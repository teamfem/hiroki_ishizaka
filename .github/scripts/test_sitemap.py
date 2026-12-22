"""Regression tests for the public blog index and sitemap updater."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

SCRIPT = Path(__file__).resolve().with_name('update-sitemap-lastmod.py')
BASE = 'https://teamfem.github.io/hiroki_ishizaka/'
NS = '{http://www.sitemaps.org/schemas/sitemap/0.9}'


class SitemapTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.map = self.root / 'sitemap.xml'
        self.map.write_text(
            f'<urlset xmlns="{NS[1:-1]}"><url><loc>{BASE}</loc></url></urlset>'
        )
        self.write('index.html', 'Home')
        self.write('blog/posts/a.html', '<script type="application/ld+json">'
                   '{"dateModified":"2026-02-03T07:00:00+09:00"}</script>')
        self.write('blog/index.html', '<a href="./posts/a.html">A</a>')
        self.git('init', '-q')
        self.commit()

    def git(self, *args):
        env = dict(os.environ, GIT_AUTHOR_DATE='2026-03-05T21:30:00Z',
                   GIT_COMMITTER_DATE='2026-03-05T21:30:00Z')
        subprocess.run(['git', '-c', 'user.name=Test', '-c', 'user.email=test@example.org',
                        '-c', 'commit.gpgsign=false', *args], cwd=self.root, env=env, check=True)

    def commit(self):
        self.git('add', '.')
        self.git('commit', '-qm', 'Fixture')

    def write(self, path, data):
        file = self.root / path
        file.parent.mkdir(exist_ok=True, parents=True)
        file.write_text(data, encoding='utf-8')

    def update(self, fails=False):
        before = self.map.read_bytes()
        run = subprocess.run([sys.executable, SCRIPT], cwd=self.root, capture_output=True, text=True)
        if fails:
            self.assertNotEqual(run.returncode, 0)
            self.assertEqual(self.map.read_bytes(), before)
            return
        self.assertEqual(run.returncode, 0, run.stderr)
        entries = ET.parse(self.map).getroot().findall(NS + 'url')
        rows = {e.findtext(NS + 'loc'): e.findtext(NS + 'lastmod') for e in entries}
        self.assertEqual(len(rows), len(entries))
        return rows

    def test_growth_and_idempotence(self):
        rows = self.update()
        self.assertEqual(rows[BASE], '2026-03-06')
        self.assertEqual(rows[BASE + 'blog/posts/a.html'], '2026-02-03')
        links = []
        for i in range(150):
            self.write(f'blog/posts/{i}.html',
                       '<meta content="2026-02-04" property="article:modified_time">')
            links.append(f'<a href="posts/{i}.html">Post</a>')
        self.write('blog/index.html', ''.join(links) + '<a href="posts/a.html#proof">A</a>')
        self.commit()
        self.assertEqual(len(self.update()), len(rows) + len(links))
        before = self.map.read_bytes()
        self.update()
        self.assertEqual(self.map.read_bytes(), before)

    def test_public_urls_only(self):
        self.write('blog/index.html', '''
            <a href="posts/a.html?a=1">A</a><a href="posts/a.html#end">A</a>
            <a href="posts/b/index.html">B</a><a href="/hiroki_ishizaka/blog/posts/b/">B</a>
            <a href="posts/no.html">N</a><a href="posts/old.html">Moved</a>
            <a href="https://example.org/blog/test.html">External</a>
            <a href="posts/old2.html">Duplicate</a><a href="posts/添付.html">New</a>''')
        self.write('blog/posts/b/index.html', '<link rel="canonical" href="./">')
        self.write('blog/posts/draft.html', 'Unlisted')
        self.write('blog/posts/no.html', '<meta name="robots" content="noindex,follow">')
        self.write('blog/posts/old.html', '<meta http-equiv="refresh" content="0;url=a.html">')
        self.write('blog/posts/old2.html', '<link rel="canonical" href="a.html">')
        self.write('blog/posts/添付.html', 'New')
        self.commit()
        self.assertEqual(set(self.update()), {BASE, BASE + 'blog/', BASE + 'blog/posts/a.html',
                                             BASE + 'blog/posts/b/', BASE + 'blog/posts/%E6%B7%BB%E4%BB%98.html'})

    def test_delete_and_broken_link(self):
        self.update()
        (self.root / 'blog/posts/a.html').unlink()
        self.update(fails=True)
        self.write('blog/index.html', '<a href="posts/new.html">New</a>')
        self.write('blog/posts/new.html', 'New')
        self.commit()
        self.assertEqual(set(self.update()), {BASE, BASE + 'blog/', BASE + 'blog/posts/new.html'})

    def test_reject_invalid_input_before_writing(self):
        self.write('blog/index.html', '')
        self.update(fails=True)
        self.write('blog/index.html', '<a href="posts/a.html">A</a>')
        self.write('blog/posts/a.html', '<meta property="article:modified_time" content="2026-02-31">')
        self.update(fails=True)
        self.map.write_text('<broken>')
        self.update(fails=True)


if __name__ == '__main__':
    unittest.main()
