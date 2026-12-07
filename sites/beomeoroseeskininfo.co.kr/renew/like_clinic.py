#!/usr/bin/env python3
"""renew/like_clinic.py — 대구피부과(beomeorosee.co.kr) 형식에 맞춘다(사용자 2026-12-07 02:31). site.json build 맨 끝에서 실행. 표준 라이브러리만, 멱등.
① 홈 카드 6쪽(홈 ItemList 주소): 카드 글(article.hubp) 아래의 개편 전 내용(머리 줄·소개 문단·큰 사진·'안내 글' 목록·옛 오시는 길 안내)을 지운다.
   폭은 대구피부과와 같게(흰 상자 1200), 맨 위 그림 740, 바탕 연분홍.
   관련 자료 = 자기를 뺀 나머지 카드 5장(카드 순서·카드 제목 그대로, runbook 37), 질문 구역(Q./답)으로 FAQPage 구조화 데이터(사용자 03:03 "다 고치자").
② 홈과 카드 6쪽만(개별 글·목록은 손대지 않음): 아래 고정 띠(전화 상담·오시는 길·맨 위로) 삭제, 퀵메뉴를 renew/quickmenu_cards.html 로, 머리말 로고와 키워드를 가로 한 줄로, 바닥글·아래 고정 메뉴를 베이비핑크로(#fde4ec · 글자 #6b4a57 · 링크 #b92f64).
③ 홈 + 카드 6쪽만: 퀵메뉴·휴대폰 아래 띠 베이비핑크(style#qm-pink). 사용자 2026-12-07 12:19 "홈카드만 변경해 항상 개별글은 건들지마" — 이 뒤로는 ②(전 쪽) 내용을 바꾸지 않는다(바꾸면 글 1,000여 쪽이 다시 올라감).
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
CARD = ('<style id="like-clinic">body{background:#fdf8fa}main.article{max-width:none!important;margin:0!important;padding:0!important;background:transparent!important}'
        '.hubp{--bg:#fdf8fa;--tint:#fbf4f7;--line:#ead9e0;--brand-soft:#f6e3ea}'
        '.hubp-fig{max-width:740px;margin-left:auto!important;margin-right:auto!important}'
        'main.article>.meta-backlink{max-width:1200px;margin:0 auto;padding:0 40px 28px;text-align:center;font-size:.9rem}'
        '.site-footer{margin-top:0!important}</style>')
QM = ('<style id="qm-pink">#qm-side{background:#fde4ec!important;box-shadow:0 10px 30px rgba(185,47,100,.20)!important}'
      '#qm-side a{color:#b92f64!important;border-top-color:rgba(185,47,100,.16)!important}#qm-side a:hover{filter:brightness(.97)!important}'
      '#qm-side .qm-home{background:#fff!important;color:#333!important}'
      '.mobile-call a{background:#fde4ec!important;color:#b92f64!important}.mobile-call a+a{border-left:1px solid #f1c7d5}</style>')
LD = re.compile(r'<script type="application/ld\+json"[^>]*>(.*?)</script>', re.S)
cards = []; names = []
import html as _h
for m in LD.finditer((out/'index.html').read_text(encoding='utf-8')):
    if '"ItemList"' in m.group(1):
        for it in json.loads(m.group(1)).get('itemListElement', []):
            x = it.get('item'); u = it.get('url') or (x.get('url') if isinstance(x, dict) else x) or ''
            rel = unquote(urlparse(u).path).strip('/')
            p = out/rel/'index.html'
            if not p.exists(): p = out/(rel + '.html')
            assert rel and p.exists(), u
            cards.append(p); names.append(('/' + rel + '/', it.get('name') or ''))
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
    me = names[cards.index(p)][0]
    lis = ''.join(f'<li><a href="{u}">{_h.escape(t)}</a></li>' for u, t in names if u != me)
    s, k = re.subn(r'(<section class="cv2-rel">\s*<h2[^>]*>관련 자료</h2>\s*<ul[^>]*>).*?(</ul>)', lambda m: m.group(1) + lis + m.group(2), s, count=1, flags=re.S); assert k == 1, p
    fq = re.search(r'<section class="cv2-faq".*?</section>', s, re.S); assert fq, p
    qa = [(re.sub(r'<[^>]+>', '', q).strip(), re.sub(r'<[^>]+>', '', a).strip()) for q, a in re.findall(r'<h3[^>]*>\s*Q\.\s*(.*?)</h3>\s*<p[^>]*>(.*?)</p>', fq.group(0), re.S)]
    assert len(qa) >= 3, (p, len(qa))
    if '"FAQPage"' not in s:
        ld = {'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [{'@type': 'Question', 'name': _h.unescape(q), 'acceptedAnswer': {'@type': 'Answer', 'text': _h.unescape(a)}} for q, a in qa]}
        s = s.replace('</head>', '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False) + '</script></head>', 1)
    s = s.replace('</head>', CARD + QM + '</head>', 1); p.write_text(s, encoding='utf-8'); nc += 1
hp = out/'index.html'; hs = hp.read_text(encoding='utf-8')
if 'id="qm-pink"' not in hs: hp.write_text(hs.replace('</head>', QM + '</head>', 1), encoding='utf-8')
na = 0
QM = (site/'renew'/'quickmenu_cards.html').read_text(encoding='utf-8').strip()   # 홈·카드 쪽 전용 퀵메뉴(네이버예약·베이비핑크)
for p in [out/'index.html'] + cards:   # 홈과 카드 6쪽만 — 개별 글·목록은 건드리지 않는다(사용자 2026-12-07 12:19 "홈카드만 변경해 항상 절대 개별글은 건들지마")
    s = p.read_text(encoding='utf-8')
    if 'id="pink-chrome"' in s: continue
    s = re.sub(r'<nav class="quick-links".*?</nav>', '', s, flags=re.S)   # 아래 띠(전화 상담·오시는 길·맨 위로) 삭제 — 사용자 11:54
    s, k = re.subn(r'<!-- quickmenu:start -->.*?<!-- quickmenu:end -->', lambda m: '<!-- quickmenu:start -->\n' + QM + '\n<!-- quickmenu:end -->', s, count=1, flags=re.S); assert k == 1, p
    p.write_text(s.replace('</head>', ALL + '</head>', 1), encoding='utf-8'); na += 1
print(f'[{sj["domain"]}] like_clinic: 카드 쪽 옛 내용 삭제·폭 {nc}쪽 · 머리말 가로·바닥 분홍·퀵메뉴 {na}쪽(홈+카드)')
