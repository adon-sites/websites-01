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
print(f'[{sj["domain"]}] renew: 홈 본문 다시 입힘')
