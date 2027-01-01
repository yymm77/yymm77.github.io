#!/usr/bin/env python3
"""サイトマップ（sitemap.xml）を作り直す道具。
使い方：リポジトリの一番上で  python3 _tools/make_sitemap.py
・玄関（index.html）からリンクでたどれるページを集める
・玄関からリンクのない入口（EXTRA に書いたもの）も、たどり始めの場所に加える
・noindex の付いたページは載せない
・前のサイトマップにあったページは更新日を引き継ぎ、抜けたページがあれば知らせる
・記録サイトでは kiroku/ の各年の articles.json の記事も載せ、記事の日付を更新日にする
"""
import re, os, html, json, glob
from urllib.parse import urljoin, urlparse, unquote, quote
from xml.sax.saxutils import escape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
name = os.path.basename(ROOT)
BASE = 'https://yymm77.github.io/' if name == 'yymm77.github.io' else f'https://yymm77.github.io/{name}/'
BP = urlparse(BASE).path

def is_noindex(t):
    return re.search(r'<meta[^>]+name=["\']robots["\'][^>]+noindex', t, re.I)

# 玄関からリンクされていない入口。新しく増えたら、ここに書き足す
EXTRA = ['sakuin/index.html', 'watabo/index.html']
EXTRA += sorted(os.path.relpath(p, ROOT).replace(os.sep, '/')
                for p in glob.glob(os.path.join(ROOT, 'sakuin', '*', 'index.html')))

# 前のサイトマップ（更新日の引き継ぎと、抜けの確認に使う）
OUT = os.path.join(ROOT, 'sitemap.xml')
old = {}
if os.path.isfile(OUT):
    for m in re.finditer(r'<loc>(.*?)</loc>(?:<lastmod>(.*?)</lastmod>)?', open(OUT, encoding='utf-8').read()):
        old[html.unescape(m[1])] = m[2]

seen, queue, pages = set(), ['index.html'] + EXTRA, {}
while queue:
    rel = queue.pop(0)
    if rel in seen: continue
    seen.add(rel)
    p = os.path.join(ROOT, rel)
    if not os.path.isfile(p): continue
    t = open(p, encoding='utf-8', errors='ignore').read()
    if is_noindex(t): continue
    pages[rel] = None
    for h in re.findall(r'href=["\']([^"\'#]+)', t):
        u = urlparse(urljoin(BASE + rel, html.unescape(h)))
        if u.netloc != 'yymm77.github.io': continue
        path = unquote(u.path)
        if not path.startswith(BP): continue
        r = path[len(BP):] or 'index.html'
        if r.endswith('/'): r += 'index.html'
        if r.endswith('.html') and r not in seen: queue.append(r)

# 記録サイトの記事（目録から）
for j in glob.glob(os.path.join(ROOT, 'kiroku', '*', 'articles.json')):
    for a in json.load(open(j, encoding='utf-8')).get('articles', []):
        rel = 'kiroku/' + a['path']
        p = os.path.join(ROOT, rel)
        if os.path.isfile(p) and not is_noindex(open(p, encoding='utf-8', errors='ignore').read()):
            pages[rel] = a.get('date') or None

def url(rel):
    if rel == 'index.html': rel = ''
    elif rel.endswith('/index.html'): rel = rel[:-len('index.html')]
    return BASE + quote(rel)

for rel in pages:
    pages[rel] = pages[rel] or old.get(url(rel))

lines = ['<?xml version="1.0" encoding="UTF-8"?>',
         '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
for rel in sorted(pages, key=lambda r: (r != 'index.html', r)):
    lines.append('  <url><loc>%s</loc>%s</url>' % (escape(url(rel)),
                 f'<lastmod>{pages[rel]}</lastmod>' if pages[rel] else ''))
lines.append('</urlset>')
open(OUT, 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
print(f'sitemap.xml：{len(pages)}ページ')
lost = sorted(set(old) - {url(r) for r in pages})
if lost:
    print(f'注意：前回あったのに抜けたページが {len(lost)}件あります')
    print('\n'.join('・' + u for u in lost))
