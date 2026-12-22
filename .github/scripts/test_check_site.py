"""Offline regression tests for the site checks. Run from any working directory."""
from contextlib import chdir
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import check_external
from check_site import audit, BASE, NS


class SiteTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(chdir(self.enterContext(tempfile.TemporaryDirectory())))
        self.put('index.html', '<a href="blog/">Blog</a>')
        self.put('blog/index.html', '<a href="post.html?q=1#%E7%AF%80">Article</a>')
        self.put('blog/post.html', '<h1 id="節">Title</h1>')
        self.put('google123.html', 'google-site-verification: google123.html')
        self.put('404.html', '<a href="/hiroki_ishizaka/">Home</a>')
        self.put('old.html', '<meta http-equiv="refresh" content="0; url=./blog/post.html">')
        self.put('draft.html', '<meta name="robots" content="noindex">')
        self.map('', 'blog/', 'blog/post.html')

    def put(self, path, content):
        file = Path(path)
        file.parent.mkdir(exist_ok=True, parents=True)
        file.write_text(content, encoding='utf-8')

    def map(self, *paths):
        entries = ''.join(f'<url><loc>{BASE}{p}</loc><lastmod>2026-12-22</lastmod></url>' for p in paths)
        self.put('sitemap.xml', f'<urlset xmlns="{NS[1:-1]}">{entries}</urlset>')

    def errors(self):
        return '\n'.join(audit()[0])

    def test_healthy_and_exclusions(self):
        self.assertEqual(audit()[:2], ([], []))
        self.map('', 'blog/', 'blog/post.html', '404.html', 'old.html', 'draft.html')
        self.assertEqual(self.errors().count('excluded or invalid'), 3)

    def test_missing_anchors_assets_and_empty_links(self):
        self.put('blog/post.html', '<a href="">Empty</a><a href="../lost/">Lost</a>'
                 '<img src="cover.png"><link rel="stylesheet" href="post.css">')
        self.put('blog/post.css', '/* url(ignored.png) */ .banner {background:url("../missing.jpg")}')
        errors = self.errors()
        for expected in ('empty target', 'anchor missing', 'lost/', 'cover.png', 'missing.jpg'):
            self.assertIn(expected, errors)
        self.assertNotIn('ignored.png', errors)

    def test_missing_registration_outside_blog(self):
        self.put('index.html', '<a href="blog/">Blog</a><a href="new/">New</a>')
        self.put('new/index.html', 'New')
        self.assertIn('new/index.html: missing from sitemap', self.errors())

    def test_orphan_and_unlisted_draft(self):
        self.put('index.html', 'Home')
        self.put('pending.html', 'Unlisted review')
        errors, warnings, _ = audit()
        self.assertTrue(any('unreachable' in e for e in errors))
        self.assertIn('pending.html', warnings[0])

    def test_duplicate_stale_and_malformed_sitemap(self):
        self.map('', 'blog/', 'blog/', 'gone.html')
        errors = self.errors()
        for message in ('duplicate URL', 'listed file missing', 'missing from sitemap.xml'):
            self.assertIn(message, errors)
        self.put('sitemap.xml', '<broken>')
        self.assertIn('sitemap.xml', self.errors())

    def test_404_navigation_and_redirect(self):
        self.put('404.html', '<a href="./">Home</a>')
        self.put('old.html', '<meta http-equiv="refresh" content="0;url=missing.html">')
        self.assertIn('project-root', self.errors())
        self.assertIn('missing.html', self.errors())

    def test_archive_collision_and_asset(self):
        self.put('index.html', '<a href="blog/">Blog</a><h2 id="focus">Focus</h2>'
                 '<script>fetch("./research-details.txt")</script>')
        self.put('research-details.txt', '<div class="section-in"><h3 id="focus">Old</h3>'
                 '<a href="absent.pdf">PDF</a></div>')
        self.assertIn('duplicate #focus', self.errors())
        self.assertIn('absent.pdf', self.errors())

    def test_generated_series_links(self):
        self.put('js/utility.js', "anchor:'../#series',max:2,prefix:'note-',pad:2")
        self.put('blog/posts/note-01.html', '<div class="section-in"></div>'
                 '<script src="../../js/utility.js"></script>')
        errors = self.errors()
        self.assertIn('note-02.html', errors)
        self.assertIn('../#series', errors)

    def test_external_deduplication(self):
        self.put('blog/post.html', '<h1 id="節">Title</h1><a href="https://example.org/#a">A</a>'
                 '<a href="https://example.org/#b">B</a>')
        self.assertEqual(list(audit()[2]), ['https://example.org/'])

    @patch('check_external.time.sleep')
    def test_external_results(self, _sleep):
        for responses, broken in [([404, 404], True), ([410, 410], True), ([404, 200], False),
                                  ([403], False), ([429], False), ([503], False)]:
            with patch('check_external.status', side_effect=responses):
                self.assertEqual(check_external.probe('https://example.org/')[1], broken)

    def test_private_targets_are_skipped(self):
        for url in ('file:///etc/hosts', 'http://127.0.0.1/', 'https://[::1]/'):
            with self.assertRaises(ValueError):
                check_external.public_url(url)


if __name__ == '__main__':
    unittest.main()
