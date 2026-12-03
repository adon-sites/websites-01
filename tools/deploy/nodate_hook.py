#!/usr/bin/env python3
"""nodate_hook.py — 홈 카드와 홈 카드로 열리는 페이지에서 화면에 보이는 발행·수정 날짜를 뺀다(2026-12-03 사용자: 병원·마케팅 전부, 동결 포함).
usage: nodate_hook.py <sites/<도메인> 경로>   빌드 출력에만 적용, 멱등. 구조화 데이터(JSON-LD)·meta 의 날짜는 그대로 둔다.
대상: 홈(index.html) + 홈의 카드 목록(ItemList)·홈 본문 안 링크가 가리키는 페이지. 글 목록·그 밖의 글은 건드리지 않는다.
지우는 자리: .hubp-meta 의 "작성 …· 수정 …·" / .hubp-card 안 <time> / .card-meta 의 <time> / .blog-meta 의 <time> / .article-date"""
import json, re, sys
from pathlib import Path
from urllib.parse import unquote

T = r'<time\b[^>]*>.*?</time>'

def strip(s):
    n = 0
    def meta(m):
        nonlocal n
        inner = m.group(2)
        new = re.sub(r'^\s*(?:작성\s*)?' + T + r'(?:\s*·\s*수정\s*' + T + r')?\s*(?:·\s*)?', '', inner, flags=re.S)
        if new != inner: n += 1
        return (m.group(1) + new + m.group(3)) if new.strip() else ''
    s = re.sub(r'(<p class="hubp-meta"[^>]*>)(.*?)(</p>)', meta, s, flags=re.S)
    def card(m):
        nonlocal n
        new, k = re.subn(r'[ \t]*' + T + r'[ \t]*\n?', '', m.group(0), flags=re.S); n += k
        return new
    s = re.sub(r'<a class="hubp-card"[^>]*>.*?</a>', card, s, flags=re.S)
    def cmeta(m):
        nonlocal n
        new = re.sub(r'^\s*' + T + r'\s*(?:·\s*)?', '', m.group(2), flags=re.S)
        if new != m.group(2): n += 1
        return (m.group(1) + new + m.group(3)) if new.strip() else ''
    s = re.sub(r'(<p class="card-meta"[^>]*>)(.*?)(</p>)', cmeta, s, flags=re.S)
    def bmeta(m):
        nonlocal n
        new, k = re.subn(T + r'\s*(?:·\s*)?', '', m.group(3), flags=re.S); n += k
        return (m.group(1) + new + m.group(4)) if re.sub(r'<[^>]+>', '', new).strip() else ''
    s = re.sub(r'(<(p|div) class="blog-meta"[^>]*>)(.*?)(</\2>)', bmeta, s, flags=re.S)
    s, k = re.subn(r'<span class="article-date"[^>]*>.*?</span>', '', s, flags=re.S); n += k
    return s, n

def page(dist, path):
    p = unquote(path.split('#')[0].split('?')[0]).strip('/')
    for c in ((dist / p / 'index.html'), (dist / (p + '.html')), (dist / p)):
        if p and c.is_file(): return c
    return None

def main():
    site = Path(sys.argv[1]).resolve(); sj = json.loads((site / 'site.json').read_text(encoding='utf-8')); dom = sj['domain']
    dist = site / (sj.get('dist') or 'public'); home = dist / 'index.html'
    if not home.exists(): print(f'[{dom}] nodate: 홈 없음'); return
    h = home.read_text(encoding='utf-8'); targets = []
    for m in re.finditer(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', h, flags=re.S):
        try: o = json.loads(m.group(1))
        except Exception: continue
        for nd in (o.get('@graph', [o]) if isinstance(o, dict) else (o if isinstance(o, list) else [])):
            if isinstance(nd, dict) and nd.get('@type') == 'ItemList':
                for it in nd.get('itemListElement', []):
                    u = it.get('url') or (it.get('item') if isinstance(it.get('item'), str) else (it.get('item') or {}).get('url'))
                    if u: targets.append(re.sub(r'^https?://[^/]+', '', u))
    mm = re.search(r'<main.*?</main>', h, flags=re.S)
    for u in re.findall(r'<a\b[^>]*href="(/[^"#?]+)"', mm.group(0) if mm else ''):
        if u.strip('/').count('/') >= 1 or u.strip('/') in ('about', 'contact', 'visit'): targets.append(u)   # 목록 페이지(/blog/ 등)는 제외
    files = {home}
    for u in targets:
        f = page(dist, u)
        if f: files.add(f)
    tot = ch = 0
    for f in sorted(files):
        s = f.read_text(encoding='utf-8'); s2, n = strip(s)
        if s2 != s: f.write_text(s2, encoding='utf-8'); ch += 1; tot += n
    print(f'[{dom}] nodate: 대상 {len(files)}쪽 중 {ch}쪽에서 날짜 {tot}곳 뺌')

if __name__ == '__main__':
    main()
