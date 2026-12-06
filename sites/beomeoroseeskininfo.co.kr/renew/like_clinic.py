#!/usr/bin/env python3
"""renew/like_clinic.py — 대구피부과(beomeorosee.co.kr) 형식에 맞춘다(사용자 2026-12-07 02:31). site.json build 맨 끝에서 실행. 표준 라이브러리만, 멱등.
① 홈 카드 6쪽(홈 ItemList 주소): 카드 글(article.hubp) 아래의 개편 전 내용(머리 줄·소개 문단·큰 사진·'안내 글' 목록·옛 오시는 길 안내)을 지운다.
   폭은 대구피부과와 같게(흰 상자 1200), 맨 위 그림 740, 바탕 연분홍.
② 전 쪽: 머리말 로고와 키워드를 가로 한 줄로, 바닥글·아래 고정 메뉴를 베이비핑크로(#fde4ec · 글자 #6b4a57 · 링크 #b92f64).
글(/journal/)·목록의 본문과 주소는 건드리지 않는다."""
import json, re
from pathlib import Path
from urllib.parse import unquote, urlparse
site = Path(__file__).resolve().parent.parent
sj = json.loads((site/'site.json').read_text(encoding='utf-8')); out = site/sj['dist']
ALL = ('<style id="pink-chrome">'
       '.site-header .brand,.header .brand{display:inline-flex!important;align-items:center;gap:6px;white-space:nowrap}'
       '.site-header .brand img,.header .brand img{margin-right:10px;flex:none}'
       '.site-footer,.footer{background:#fde4ec!important;color:#6b4a57!important;border-top:1px solid #f4cfdb!important}'
       '.site-footer strong,.footer h2{color:#b92f64!important}.site-footer a,.footer a{color:#b92f64!important}.site-footer a:hover,.footer a:hover{color:#8f2450!important}'
       '.footer .disclaimer,.footer-bottom,.footer small{color:#8a6976!important;border-color:#f1c7d5!important}'
       '.quick-links{background:#fde4ec!important;box-shadow:0 10px 30px rgba(185,47,100,.18)!important}.quick-links a{color:#b92f64!important;border-color:#f1c7d5!important}'
       '.mobile-call{background:#fde4ec!important;border-top:1px solid #f4cfdb}.mobile-call a{color:#b92f64!important;border-color:#f1c7d5!important}'
       '</style>')
CARD = ('<style id="like-clinic">body{background:#fdf8fa}main.article.hub-page{max-width:none!important;margin:0!important;padding:0!important;background:transparent!important}'
        '.hubp{--bg:#fdf8fa;--tint:#fbf4f7;--line:#ead9e0;--brand-soft:#f6e3ea}'
        '.hubp-fig{max-width:740px;margin-left:auto!important;margin-right:auto!important}'
        'main.article.hub-page>.meta-backlink{max-width:1200px;margin:0 auto;padding:0 40px 28px;text-align:center;font-size:.9rem}'
        '.site-footer{margin-top:0!important}</style>')
LD = re.compile(r'<script type="application/ld\+json"[^>]*>(.*?)</script>', re.S)
cards = []
for m in LD.finditer((out/'index.html').read_text(encoding='utf-8')):
    if '"ItemList"' in m.group(1):
        for it in json.loads(m.group(1)).get('itemListElement', []):
            x = it.get('item'); u = it.get('url') or (x.get('url') if isinstance(x, dict) else x) or ''
            rel = unquote(urlparse(u).path).strip('/')
            p = out/rel/'index.html'
            if not p.exists(): p = out/(rel + '.html')
            assert rel and p.exists(), u
            cards.append(p)
        break
assert len(cards) == 6, len(cards)
nc = 0
for p in cards:
    s = p.read_text(encoding='utf-8')
    if 'id="like-clinic"' in s: continue
    a = s.index('</article>', s.index('<article class="hubp"')) + len('</article>'); b = s.index('</main>', a)
    seg = s[a:b]; assert 'class="hubp' not in seg and '<section id="c' not in seg, p
    keep = re.search(r'<p class="meta-backlink"[^>]*>.*?</p>', seg, re.S)
    s = s[:a] + '\n' + (keep.group(0) if keep else '') + s[b:]
    s = s.replace('</head>', CARD + '</head>', 1); p.write_text(s, encoding='utf-8'); nc += 1
na = 0
for p in out.rglob('*.html'):
    s = p.read_text(encoding='utf-8', errors='replace')
    if 'id="pink-chrome"' in s or '</head>' not in s: continue
    p.write_text(s.replace('</head>', ALL + '</head>', 1), encoding='utf-8'); na += 1
print(f'[{sj["domain"]}] like_clinic: 카드 쪽 옛 내용 삭제·폭 {nc}쪽 · 머리말 가로·바닥 분홍 {na}쪽')
