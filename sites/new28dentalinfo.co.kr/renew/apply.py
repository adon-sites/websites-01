#!/usr/bin/env python3
"""renew/apply.py — 개편(카드 6장·카드 글·홈 글·통이미지·지도) 결과를 빌드 출력에 다시 입힌다. 생성기 사이트는 배포마다 dist 를 새로 만들므로
scripts/build.py 바로 뒤(site.json build)에서 실행한다. 표준 라이브러리만 쓴다. 멱등. 사진·renew.css 는 static/ 에 있어 빌드 때 dist 로 복사된다.
데이터: renew/home.json(홈 본문·FAQ·카드 목록 구조화 데이터), renew/cards.json(카드 페이지 6쪽 맨 위 글).
글(/blog/ 등)·목록·주소는 건드리지 않는다."""
import json, re, sys
from pathlib import Path
from urllib.parse import unquote
site = Path(__file__).resolve().parent.parent
sj = json.loads((site/'site.json').read_text(encoding='utf-8')); out = site/sj['dist']
R = site/'renew'; H = json.loads((R/'home.json').read_text(encoding='utf-8')); C = json.loads((R/'cards.json').read_text(encoding='utf-8'))
LD = re.compile(r'<script type="application/ld\+json"[^>]*>(.*?)</script>', re.S)
def main_inner(t, new):
    a = t.index('<main'); a = t.index('>', a) + 1; b = t.index('</main>'); return t[:a] + new + t[b:]
# 홈
hp = out/'index.html'; t = hp.read_text(encoding='utf-8')
t = main_inner(t, H['main'])
t = re.sub(r'<link rel="stylesheet" href="/renew\.css[^"]*">', '', t)
t = t.replace('</head>', f'<link rel="stylesheet" href="{H["css"]}"></head>', 1)
for m in list(LD.finditer(t)):
    if 'FAQPage' in m.group(1): t = t.replace(m.group(0), '', 1)
t = t.replace('</head>', H['faq_ld'] + '</head>', 1)
for m in LD.finditer(t):
    if '"ItemList"' in m.group(1):
        j = json.loads(m.group(1)); j['itemListElement'] = H['items']; j['numberOfItems'] = len(H['items'])
        t = t.replace(m.group(1), json.dumps(j, ensure_ascii=False), 1); break
hp.write_text(t, encoding='utf-8')
# 카드 페이지
kw = H['kw']; n = 0
for u, blk in C['pages'].items():
    p = out/unquote(u).strip('/')/'index.html'
    if not p.exists(): print('renew: 없음', u); continue
    s = p.read_text(encoding='utf-8')
    s = re.sub(r'<article class="hubp">.*?</article>\s*', '', s, flags=re.S)
    s = re.sub(r'<style id="cardpost(?:-vars)?">.*?</style>', '', s, flags=re.S)
    s = s.replace('</head>', C['head'] + '</head>', 1)
    i = s.index('<body'); body = re.sub(r'<h1(\b[^>]*)>', r'<h2\1>', s[i:]).replace('</h1>', '</h2>'); s = s[:i] + body
    a = s.index('<main'); a = s.index('>', a) + 1; s = s[:a] + '\n' + blk + '\n' + s[a:]
    def kwt(m): v = m.group(2); return m.group(0) if v.startswith(kw) else m.group(1) + f'{kw}, ' + v + m.group(3)
    s = re.sub(r'(<title>)([^<]*)(</title>)', kwt, s, count=1)
    s = re.sub(r'(<meta property="og:title" content=")([^"]*)(")', kwt, s, count=1)
    p.write_text(s, encoding='utf-8'); n += 1
cvs = R/'cv2'/'cv2.json'   # 콘텐츠 가이드 형식(CONTENT_V2): 빌드 결과에 첫 문단·그림·질문·관련 자료를 넣는다
if cvs.exists():
    import subprocess
    r = subprocess.run([sys.executable, str(R/'cv2'/'apply_cv2.py'), str(out), str(cvs)], capture_output=True, text=True)
    print(r.stdout.strip(), r.stderr[-400:] if r.returncode else '')
    if r.returncode: sys.exit('cv2 적용 실패')
ask = R/'cv2'/'ask.json'   # 카드 끝 체크 상자(runbook 30)
if ask.exists():
    import subprocess
    r = subprocess.run([sys.executable, str(R/'cv2'/'static_ask.py'), str(out), str(ask)], capture_output=True, text=True)
    print(r.stdout.strip(), r.stderr[-400:] if r.returncode else '')
    if r.returncode: sys.exit('체크 상자 실패')
    r = subprocess.run([sys.executable, str(R/'cv2'/'card_nav.py'), str(out), ','.join(json.loads(ask.read_text(encoding='utf-8')))], capture_output=True, text=True)   # 카드 쪽 맨 위 메뉴 줄 빼기(runbook 26)
    print(r.stdout.strip())
cv4 = R/'cardv4'   # 새 홈 카드(카드 v4, 사용자 12-01 21:25)
if (cv4/'apply.py').exists():
    import subprocess, glob
    spec = [x for x in glob.glob(str(cv4/'*.json'))][0]
    r = subprocess.run([sys.executable, str(cv4/'apply.py'), str(out), spec, str(cv4)], capture_output=True, text=True)
    print(r.stdout.strip(), r.stderr[-400:] if r.returncode else '')
    if r.returncode: sys.exit('카드 v4 실패')
print(f'[{sj["domain"]}] renew: 홈 본문·카드 페이지 {n}쪽 다시 입힘')
