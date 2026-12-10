#!/usr/bin/env python3
"""Sanitize stored public-domain source HTML without changing its readable text."""
import hashlib
from html import escape
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys
from urllib.parse import urljoin, urlsplit

ALLOWED = {'p', 'i', 'em', 'b', 'strong', 'a', 'section', 'h2', 'h3', 'h4',
           'ol', 'ul', 'li', 'br', 'span', 'sup', 'sub', 'blockquote'}
BLOCKED = {'script', 'style', 'iframe', 'object', 'embed', 'svg', 'math', 'template'}
VOID = {'br', 'img', 'hr', 'input', 'meta', 'link', 'embed', 'wbr', 'source'}

class Text(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.text = []
        self.ids = set()
    def handle_starttag(self, tag, attributes):
        value = dict(attributes).get('id', '')
        if tag in ALLOWED and re.fullmatch(r'[A-Za-z][A-Za-z0-9_.:-]*', value):
            self.ids.add(value)
    def handle_data(self, value):
        self.text.append(value)
    def normalized(self):
        return ' '.join(''.join(self.text).split())

class SourceHTML(HTMLParser):
    def __init__(self, source_url, ids):
        super().__init__(convert_charrefs=True)
        self.source_url = source_url
        self.ids = ids
        self.output = []
        self.blocked = []
    def handle_starttag(self, tag, attributes):
        if self.blocked or tag in BLOCKED:
            if tag not in VOID:
                self.blocked.append(tag)
            return
        if tag not in ALLOWED:
            return
        safe = []
        for name, value in attributes:
            if value is None:
                continue
            if name == 'id' and re.fullmatch(r'[A-Za-z][A-Za-z0-9_.:-]*', value):
                safe.append((name, value))
            elif name == 'class' and re.fullmatch(r'[A-Za-z0-9_ -]+', value):
                safe.append((name, value))
            elif name == 'title':
                safe.append((name, value))
            elif name == 'href' and tag == 'a':
                if value.startswith('#') and re.fullmatch(r'#[A-Za-z][A-Za-z0-9_.:-]*', value):
                    if value[1:] in self.ids:
                        safe.append((name, value))
                else:
                    url = urljoin(self.source_url, value)
                    parsed = urlsplit(url)
                    if parsed.scheme == 'https' and parsed.netloc and not parsed.username and not parsed.password and not re.search(r'[\s\x00-\x1f\\]', url):
                        safe.extend([('href', url), ('rel', 'noopener noreferrer')])
        self.output.append('<' + tag + ''.join(' ' + k + '="' + escape(v, quote=True) + '"' for k, v in safe) + '>')
    def handle_endtag(self, tag):
        if self.blocked:
            if tag in self.blocked:
                index = len(self.blocked) - 1 - self.blocked[::-1].index(tag)
                self.blocked = self.blocked[:index]
            return
        if tag in ALLOWED and tag not in VOID:
            self.output.append('</' + tag + '>')
    def handle_startendtag(self, tag, attributes):
        self.handle_starttag(tag, attributes)
        if tag not in VOID:
            self.handle_endtag(tag)
    def handle_data(self, value):
        if not self.blocked:
            self.output.append(escape(value, quote=False))

def sanitize(source, source_url):
    text = Text()
    text.feed(source)
    parser = SourceHTML(source_url, text.ids)
    parser.feed(source)
    parser.close()
    return ''.join(parser.output)

def render_sources():
    root = Path(__file__).resolve().parents[1]
    output = {}
    for file in sorted((root / 'content/classic-sermons/whitefield/originals').glob('*.json')):
        data = json.loads(file.read_text())
        if 'public domain' not in data.get('source', {}).get('license', '').lower():
            raise ValueError('Unverified licence: ' + file.name)
        primary = next(t for t in data['texts'] if t.get('lang') == 'en' and t.get('role') == 'primary')
        html = sanitize(primary['html'], data['url'])
        before, after = Text(), Text()
        before.feed(primary['html'])
        after.feed(html)
        if not before.normalized() or before.normalized() != after.normalized():
            raise ValueError('Readable source text was changed: ' + file.name)
        output[file.stem] = {'html': html, 'sourceId': data['id'],
                            'textHash': hashlib.sha256(before.normalized().encode()).hexdigest()}
    json.dump(output, sys.stdout, ensure_ascii=False)

if __name__ == '__main__':
    render_sources()
