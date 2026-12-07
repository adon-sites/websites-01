#!/usr/bin/env python3
"""scripts/cards_only.py — 홈과 홈 카드 6쪽에만 거는 것(개별 글·목록은 건드리지 않는다: 사용자 2026-12-07 12:19 "홈카드만 변경해 항상 절대 개별글은 건들지마").
site.json build 에서 scripts/build.py 뒤에 실행. 멱등.
① 퀵메뉴를 scripts/quickmenu_cards.html(네이버예약 포함)로 ② 바닥글·휴대폰 아래 띠 베이비핑크를 쪽 안 style 로(공용 CSS 가 브라우저에 남아 예전 색으로 보이는 것 대비)"""
import json, re
from pathlib import Path
from urllib.parse import unquote, urlparse
site = Path(__file__).resolve().parent.parent; out = site/'docs'
QM = (site/'scripts'/'quickmenu_cards.html').read_text(encoding='utf-8').strip()
CSS = ('<style id="cards-pink">.sh-footer{background:#fde4ec!important;color:#6b4a57!important;border-top:1px solid #f4cfdb!important}.sh-footer strong{color:#b92f64!important}'
       '.sh-footer a{color:#b92f64!important}.sh-footer .sh-footer-note{border-top-color:#f1c7d5!important;color:#8a6976!important}'
       '@media(max-width:800px){.sh-mobile-call{background:#fde4ec!important;border-top:1px solid #f4cfdb}.sh-mobile-call a{color:#b92f64!important;border-right-color:#f1c7d5!important}}</style>')
pages = [out/'index.html']
for m in re.finditer(r'<script type="application/ld\+json"[^>]*>(.*?)</script>', pages[0].read_text(encoding='utf-8'), re.S):
    if '"ItemList"' in m.group(1):
        for it in json.loads(m.group(1)).get('itemListElement', []):
            x = it.get('item'); u = it.get('url') or (x.get('url') if isinstance(x, dict) else x) or ''
            p = out/unquote(urlparse(u).path).strip('/')/'index.html'; assert p.exists(), u; pages.append(p)
        break
assert len(pages) == 7, len(pages)
n = 0
for p in pages:
    s = p.read_text(encoding='utf-8'); o = s
    s, k = re.subn(r'<!-- quickmenu:start -->.*?<!-- quickmenu:end -->', lambda m: '<!-- quickmenu:start -->\n' + QM + '\n<!-- quickmenu:end -->', s, count=1, flags=re.S); assert k == 1, p
    s = re.sub(r'<style id="cards-pink">.*?</style>', '', s, flags=re.S).replace('</head>', CSS + '</head>', 1)
    if s != o: p.write_text(s, encoding='utf-8'); n += 1
print(f'[beomeorosee.co.kr] cards_only: 홈+카드 {len(pages)}쪽 가운데 {n}쪽 고침')
