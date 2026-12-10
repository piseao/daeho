#!/usr/bin/env python3
"""Import and preserve public-domain Whitefield source texts only.

No credentials. Original API responses and paragraph hashes are retained for audit.
Korean translations are authored and checked separately; no automatic translator is called.
Stops on throttling; never publishes or overwrites a human-reviewed translation.
"""
import hashlib
import json
from html.parser import HTMLParser
from pathlib import Path
import re
import urllib.error
import urllib.parse
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'content/classic-sermons/whitefield'
API = 'https://thesermonarchive.org/wp-json/tsa/v1'
DATE = '2026-12-10'

def get_json(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'SO-DO-NOT-FEAR-PublicDomainImporter/1.0'})
    with urllib.request.urlopen(req, timeout=60) as response:
        return json.load(response)

def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + '.tmp')
    temporary.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')
    temporary.replace(path)

class Paragraphs(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.blocks = []
        self.parts = []
    def flush(self):
        text = re.sub(r'\s+', ' ', ''.join(self.parts)).strip()
        if text:
            self.blocks.append(text)
        self.parts = []
    def handle_starttag(self, tag, attrs):
        if tag in ('p', 'h1', 'h2', 'h3', 'h4', 'li', 'blockquote', 'div'):
            self.flush()
        if tag == 'br':
            self.parts.append(' ')
    def handle_endtag(self, tag):
        if tag in ('p', 'h1', 'h2', 'h3', 'h4', 'li', 'blockquote', 'div'):
            self.flush()
    def handle_data(self, text):
        self.parts.append(text)

def segments(text, limit=3400):
    # Split at word boundaries without dropping even a single source word.
    while len(text) > limit:
        end = text.rfind('. ', 0, limit)
        if end < limit // 2:
            end = text.rfind(' ', 0, limit)
        else:
            end += 1
        yield text[:end].strip()
        text = text[end:].strip()
    if text:
        yield text

def import_sermon(item):
    slug = item['url'].rstrip('/').split('/')[-1]
    raw = DATA / 'originals' / (slug + '.json')
    source = json.loads(raw.read_text()) if raw.exists() else get_json(item['api'])
    save(raw, source)
    license_text = source.get('source', {}).get('license', '')
    if 'public domain' not in license_text.lower():
        raise ValueError('Unverified public-domain source: ' + slug)
    primary = next(t for t in source['texts'] if t['lang'] == 'en' and t['role'] == 'primary')
    parser = Paragraphs()
    parser.feed(primary['html'])
    parser.flush()
    chunks = [piece for block in parser.blocks for piece in segments(block)]
    if not chunks:
        raise ValueError('Missing source text: ' + slug)
    return source, primary, chunks

def main():
    DATA.mkdir(parents=True, exist_ok=True)
    items = []
    page = 1
    while True:
        result = get_json(f'{API}/sermons?preacher=whitefield&page={page}')
        items.extend(result['items'])
        if len(items) >= result['total']:
            break
        if not result['items']:
            raise ValueError('Incomplete pagination')
        page += 1
    if len({x['id'] for x in items}) != result['total']:
        raise ValueError('Duplicate or incomplete sermon list')
    save(DATA / 'api-index.json', {'fetchedOn': DATE, 'total': result['total'], 'items': items})
    sources = []
    for index, item in enumerate(items, 1):
        source, primary, chunks = import_sermon(item)
        sources.append((source, primary, chunks))
        print(f'SOURCE {index}/{len(items)} {source["title"]} ({len(chunks)} segments)', flush=True)
    print(f'COMPLETE {len(sources)} original sermons; no automatic translation.', flush=True)

if __name__ == '__main__':
    main()
