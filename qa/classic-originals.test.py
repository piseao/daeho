#!/usr/bin/env python3
"""Verify every published English sermon preserves the complete source text."""
import importlib.util
from html.parser import HTMLParser
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('classic_source_html', ROOT / 'tools/classic-source-html.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

class PublishedText(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.depth = 0
        self.text = []
        self.ids = set()
        self.fragments = []
    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        if attrs.get('id'):
            self.ids.add(attrs['id'])
        if tag == 'a' and attrs.get('href', '').startswith('#'):
            self.fragments.append(attrs['href'][1:])
        if tag == 'div':
            if self.depth:
                self.depth += 1
            elif attrs.get('id') == 'original-text':
                self.depth = 1
    def handle_endtag(self, tag):
        if tag == 'div' and self.depth:
            self.depth -= 1
    def handle_data(self, text):
        if self.depth:
            self.text.append(text)
    def normalized(self):
        return ' '.join(''.join(self.text).split())

count = 0
for file in sorted((ROOT / 'content/classic-sermons/whitefield/originals').glob('*.json')):
    source = json.loads(file.read_text())
    primary = next(t for t in source['texts'] if t['lang'] == 'en' and t['role'] == 'primary')
    original = module.Text()
    original.feed(primary['html'])
    path = f'classic-sermons/whitefield/{file.stem}/original/index.html'
    rendered = (ROOT / path).read_text()
    published = PublishedText()
    published.feed(rendered)
    assert published.normalized() == original.normalized(), f'Incomplete/changed source: {path}'
    assert published.normalized(), path
    assert '<html lang="en">' in rendered, path
    assert f'rel="canonical" href="https://sodonotfear.com/{path[:-10]}"' in rendered, path
    assert len(re.findall(r'<h1[ >]', rendered)) == 1, path
    assert source['url'] in rendered, path
    assert all(fragment in published.ids for fragment in published.fragments), f'Broken footnote: {path}'
    assert not re.search(r'<(?:iframe|object|embed)\b|\son[a-z]+\s*=|javascript:', rendered, re.I), path
    schemas = [json.loads(s) for s in re.findall(r'<script type="application/ld\+json">(.*?)</script>', rendered)]
    assert any(s.get('@type') == 'Article' and s['inLanguage'] == 'en' for s in schemas), path
    assert any(n.get('@type') == 'WebPage' and n['inLanguage'] == 'en' for s in schemas for n in s.get('@graph', [])), path
    count += 1
assert count == 62, count

fixture = '<p id="p1" onclick="bad()">Keep &amp; <i>this</i><a href="javascript:alert(1)">word</a></p><script>alert(1)</script><svg><script>bad()</script></svg><sup><a href="#fn1">1</a></sup><p id="fn1">Footnote</p>'
cleaned = module.sanitize(fixture, 'https://example.org/sermon/')
assert 'onclick' not in cleaned and 'javascript:' not in cleaned and '<script' not in cleaned and '<svg' not in cleaned
assert 'Keep &amp; <i>this</i>' in cleaned and '<a href="#fn1">1</a>' in cleaned and 'Footnote' in cleaned
print(f'PASS: {count} complete English originals match source text; footnotes, canonical, language, metadata and sanitizer verified.')
