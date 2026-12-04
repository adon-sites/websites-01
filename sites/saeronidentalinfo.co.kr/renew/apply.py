#!/usr/bin/env python3
"""renew/apply.py — 홈 개편(2026-12-04)을 빌드 출력에 입힌다. scripts/build.py 바로 뒤(site.json build)에서 실행. 표준 라이브러리만, 멱등.
홈만 바꾼다: 카드 6장(원래 모양, 번호 줄 없음, 글자 넣은 사진) → 통이미지 → 지도 → 해시태그 → 글 → 진료시간과 오시는 길. 머리글 왼쪽에 로고.
글(/blog/)·카드 페이지·주소는 건드리지 않는다. 자료는 site-ops generators/saeronidentalinfo.co.kr/compose.py 가 만든다."""
import json, re, shutil
from pathlib import Path
site = Path(__file__).resolve().parent.parent
sj = json.loads((site/'site.json').read_text(encoding='utf-8')); out = site/sj['dist']
R = site/'renew'; H = json.loads((R/'home.json').read_text(encoding='utf-8')); A = R/'assets'
for f in A.rglob('*'):
    if f.is_file():
        d = out/f.relative_to(A); d.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(f, d)
hp = out/'index.html'; t = hp.read_text(encoding='utf-8')
a = t.index('<main'); a = t.index('>', a) + 1; b = t.index('</main>')
m = t[a:b]; c0 = m.index('<section class="wrap homepage-carousel"'); c1 = m.index('</section>', c0) + len('</section>')
cards = re.sub(r'<p class="kicker">.*?</p>', '', m[c0:c1], flags=re.S)
t = t[:a] + cards + '\n' + H['tail'] + '\n' + t[b:]
names = '|'.join(re.escape(n) for n in H['cards'])
t = re.sub(r'/images/(' + names + r')-photo(-small)?\.(jpg|webp)', r'/images/card-\1-t\2.\3', t)
t = re.sub(r'(<a class="brand"[^>]*>)(?!<img)', lambda x: x.group(1) + H['logo'], t, count=1)
t = re.sub(r'<script type="application/ld\+json" id="home-faq-schema">.*?</script>', '', t, flags=re.S)
t = re.sub(r'<link rel="stylesheet" href="/renew-home\.css[^"]*">', '', t)
t = t.replace('</head>', f'<link rel="stylesheet" href="{H["css"]}">' + H['faq_ld'] + '</head>', 1)
t = re.sub(r'<script id="v2-home-toc">.*?</script>\s*', '', t, flags=re.S).replace('</body>', H['toc_js'] + '</body>', 1)
assert t.count('<h1') == 1, f'h1 {t.count("<h1")}개'
hp.write_text(t, encoding='utf-8')
# 카드 페이지 6곳에 구글 지도(사용자 2026-12-04 "홈카드 6장 안에 전부 구글지도"): '내 치아 상태에 맞는 상담' 상자 바로 앞. 멱등.
MAP = ('<section class="card-map" id="card-map" style="margin:44px 0 36px"><h2>새론이치과의원 오시는 길</h2>'
       '<p>경남 김해시 내외중앙로 68, 3층 (우리은행 옆) · 치과 옆 대호주차장</p>'
       '<div style="border:1px solid #d3e3ec;border-radius:10px;overflow:hidden;margin-top:14px">'
       '<iframe src="https://www.google.com/maps?q=%EC%83%88%EB%A1%A0%EC%9D%B4%EC%B9%98%EA%B3%BC%EC%9D%98%EC%9B%90+%EA%B2%BD%EB%82%A8+%EA%B9%80%ED%95%B4%EC%8B%9C+%EB%82%B4%EC%99%B8%EC%A4%91%EC%95%99%EB%A1%9C+68&amp;z=17&amp;hl=ko&amp;output=embed" '
       'title="새론이치과의원 구글 지도" loading="lazy" referrerpolicy="no-referrer-when-downgrade" allowfullscreen style="display:block;width:100%;height:min(520px,70vw);border:0"></iframe></div></section>')
AT = '<div class="callout"><h2>내 치아 상태에 맞는 상담</h2>'; nm = 0
for slug in ['clinic', 'implant', 'cavity', 'aesthetic', 'wisdom-tooth', 'hours']:
    p = out/slug/'index.html'; s = p.read_text(encoding='utf-8')
    if 'id="card-map"' in s: continue
    assert s.count(AT) == 1, f'{slug}: 지도 자리 {s.count(AT)}곳'
    p.write_text(s.replace(AT, MAP + AT, 1), encoding='utf-8'); nm += 1
print(f'[{sj["domain"]}] renew: 홈 본문 다시 입힘 · 카드 페이지 지도 {nm}쪽')
# --- 카드 페이지 6곳에 답 문단 · 자주 묻는 질문 · 관련 자료 (renew/card_guide.json, 2026-12-05 사용자 "진행해"). 멱등.
import html as _h
CG = json.loads((R/'card_guide.json').read_text(encoding='utf-8')); ng = 0
CGCSS = ('<style id="cg-css">.cg-lead{margin:22px 0 6px;padding:16px 18px;border-left:4px solid var(--primary,#1c6c8c);background:#f3f8fb;border-radius:0 10px 10px 0;line-height:1.8}'
         '.cg-faq{margin:44px 0 0}.cg-faq h3{font-size:1.05rem;margin:20px 0 6px}.cg-faq p{margin:0 0 6px}.cg-rel{margin:36px 0 0}.cg-rel ul{margin:10px 0 0;padding-left:20px}.cg-rel li{margin:6px 0}</style>')
for slug, g in CG.items():
    p = out/slug/'index.html'; s = p.read_text(encoding='utf-8')
    if 'id="cg-css"' in s: continue
    hero_end = s.index('<nav class="article-contents"'); mp = s.index('<section class="card-map" id="card-map"')
    lead = f'<p class="cg-lead"><strong>{_h.escape(g["lead"][0])}</strong> {_h.escape(g["lead"][1])}</p>'
    tail = ''
    if g['faq']:
        tail += f'<section class="cg-faq" id="cg-faq"><h2>{_h.escape(g["faq_title"])}</h2>' + ''.join(f'<h3>Q. {_h.escape(q)}</h3><p>{_h.escape(a)}</p>' for q, a in g['faq']) + '</section>'
    tail += '<section class="cg-rel"><h2>관련 자료</h2><ul>' + ''.join(f'<li><a href="{u}">{_h.escape(n)}</a></li>' for u, n in g['rel']) + '</ul></section>'
    s = s[:hero_end] + lead + s[hero_end:mp] + tail + s[mp:]
    head = CGCSS
    if g['faq']:
        head += '<script type="application/ld+json" id="cg-faq-ld">' + json.dumps({'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [{'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in g['faq']]}, ensure_ascii=False) + '</script>'
    p.write_text(s.replace('</head>', head + '</head>', 1), encoding='utf-8'); ng += 1
print(f'[{sj["domain"]}] renew: 카드 페이지 답 문단·질문·관련 자료 {ng}쪽')
