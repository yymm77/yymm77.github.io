#!/usr/bin/env python3
"""記録サイトの記事を点検する道具（調べるだけで、ファイルは書き換えない）。
使い方：記事を載せる前に、リポジトリの一番上で  python3 _tools/check_kiroku.py
・アクセス解析が、どの記事にも一つずつ入っているか
・記事のファイルと目録（articles.json）に、過不足や重複がないか
年ごとのフォルダ（kiroku/2026/、kiroku/2027/ …）をすべて調べる。
問題があれば内容を表示し、終了コード 1 で終わる。
"""
import collections, glob, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GA = 'G-V0EMF3WHLM'
MUST = ('id', 'title', 'date', 'type', 'category', 'path')
bad = []

years = sorted(d for d in glob.glob(os.path.join(ROOT, 'kiroku', '*'))
               if os.path.isdir(d) and re.fullmatch(r'\d{4}', os.path.basename(d)))
if not years:
    bad.append('年のフォルダが見つかりません')

for d in years:
    y = os.path.basename(d)
    files = {f'{y}/{os.path.basename(p)}' for p in glob.glob(os.path.join(d, '*.html'))}
    for f in sorted(files):
        with open(os.path.join(ROOT, 'kiroku', f), encoding='utf-8') as h:
            s = h.read()
        n = len(re.findall(r"gtag\(\s*'config'\s*,\s*'" + GA + "'", s))
        if n == 0 or 'googletagmanager.com/gtag/js?id=' + GA not in s:
            bad.append(f'アクセス解析が入っていません：{f}')
        elif n > 1:
            bad.append(f'アクセス解析が{n}つ入っています：{f}')
    try:
        with open(os.path.join(d, 'articles.json'), encoding='utf-8') as h:
            arts = json.load(h)['articles']
    except (OSError, ValueError, KeyError, TypeError) as e:
        bad.append(f'目録が読めません：{y}/articles.json（{e}）')
        continue
    for a in arts:
        lack = [k for k in MUST if not a.get(k)]
        if lack:
            bad.append(f'目録の項目が足りません：{a.get("id") or a.get("title")}（{"、".join(lack)}）')
    paths = [a.get('path') or '' for a in arts]
    bad += [f'目録に載っていない記事：{f}' for f in sorted(files - set(paths))]
    bad += [f'目録にあるのにファイルがない：{p}' for p in sorted(set(paths) - files) if p]
    for key in ('id', 'path'):
        c = collections.Counter(a.get(key) for a in arts if a.get(key))
        bad += [f'目録で重複しています：{v}（{n}回）' for v, n in c.items() if n > 1]
    print(f'{y}年：記事 {len(files)}本、目録 {len(arts)}件')

if bad:
    print(f'\n直すところが {len(bad)}件あります')
    print('\n'.join('・' + b for b in bad))
    sys.exit(1)
print('問題ありません')
