"""2026-12-11 사용자 "나의계절의원 로고 바꾸자 · 슬로건 제외 가로형을 헤더에" + "개별글은 건드리지마 홈과 홈카드만":
머리 로고를 병원 공식 가로 로고(images/logo-ms-h.png)로 바꾸는 일은 홈과 홈 카드 6쪽에만 한다(글 쪽은 옛 로고 그대로). 빌드 마지막 단계."""
import re
from pathlib import Path
D = Path(__file__).resolve().parent.parent / 'dist'
OLD = '<img class="brand-logo" src="/images/logo-trim.png" alt="나의계절의원 로고" width="326" height="303" style="border-radius:0;background:none">'
NEW = '<img class="brand-logo brand-logo-h" src="/images/logo-ms-h.png" alt="나의계절의원" width="353" height="96">'
home = (D / 'index.html').read_text(encoding='utf-8')
ul = re.search(r'<ul class="featured-list">(.*?)</ul>', home, re.S).group(1)
links = []
for h in re.findall(r'<a [^>]*href="(/[^"]*)"', ul):
    if h not in links: links.append(h)
links = links[:6]
pages = [D / 'index.html'] + [D / h.strip('/') / 'index.html' for h in links]
n = 0
for p in pages:
    t = p.read_text(encoding='utf-8')
    if OLD in t: p.write_text(t.replace(OLD, NEW), encoding='utf-8'); n += 1
print(f'[myseasonclinicinfo.co.kr] 머리 가로 로고: 홈·카드 {len(pages)}쪽 중 {n}쪽 바꿈 {links}')
