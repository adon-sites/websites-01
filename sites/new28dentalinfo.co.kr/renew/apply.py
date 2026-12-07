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
# 보강(renew/boost.json, 2026-12-04): 카드 쪽 오른쪽 위 '시흥치과'(홈 링크) · 카드 쪽 그림을 원내 사진으로 · 주제별 FAQ(Q·A 순번, 펼침) · 홈 실사진과 섹션 추가. 멱등.
bz = R/'boost.json'
if bz.exists():
    import html as _h2, shutil as _sh
    Z = json.loads(bz.read_text(encoding='utf-8')); E2 = _h2.escape
    for f in (R/'assets').rglob('*'):
        if f.is_file():
            d = out/f.relative_to(R/'assets'); d.parent.mkdir(parents=True, exist_ok=True); _sh.copy2(f, d)
    BCSS = ('<style id="renew-boost">.cv2-fig.real img{max-width:820px;margin:0 auto}'
            '.cp-faq{margin-top:34px}.cp-faq .qa-item{padding:16px 0;border-bottom:1px solid #e3e6ea}.cp-faq .qa-item h3{font-size:1.02rem;margin:0 0 6px}.cp-faq .qa-item p{margin:0}'
            '.cp-faq b.q{color:var(--brand,#1c4b77);margin-right:4px}.cp-faq b.a{color:var(--brand-deep,#104078);margin-right:4px}'
            'header.site .wrap.header{display:flex;align-items:center;justify-content:space-between;gap:12px}'
            'header.site .header-home{font-size:.88rem;font-weight:600;color:inherit;text-decoration:none;border:1px solid currentColor;border-radius:999px;padding:5px 13px;opacity:.8;white-space:nowrap}</style>')
    def _imgs(s, mp, u):
        for old, nw in mp.items():
            tag = f'<img src="{nw["src"]}" width="1200" height="800" alt="{E2(nw["alt"])}" loading="lazy" decoding="async">'
            fg = re.compile(r'<figure class="cv2-fig[^"]*">\s*<img src="' + re.escape(old) + r'"[^>]*>.*?</figure>', re.S)
            s, k = fg.subn(lambda m: '<figure class="cv2-fig real">' + tag + '</figure>', s, count=1)
            if not k:
                s, k = re.subn(r'<img src="' + re.escape(old) + r'"[^>]*>', lambda m: tag.replace('<img ', '<img style="width:100%;height:auto;display:block;border-radius:12px" ', 1), s, count=1)
            assert k == 1, (u, old)
        return s
    t = hp.read_text(encoding='utf-8')
    if 'id="renew-boost"' not in t:
        hz = Z['home']; t = _imgs(t, hz.get('imgs', {}), '/')
        n0 = len(re.findall(r'<h2 id="s\d+">', t))
        for i, sc in enumerate(hz.get('sections', [])):
            sid = f's{n0 + 1 + i}'; a = f'<h2 id="{sc["before_id"]}">'; assert t.count(a) == 1, a
            t = t.replace(a, f'<h2 id="{sid}">{E2(sc["title"])}</h2>\n{sc["html"]}\n' + a, 1)
            li = f'<li><a href="#{sc["before_id"]}">'; assert t.count(li) == 1, li
            t = t.replace(li, f'<li><a href="#{sid}">{E2(sc["title"])}</a></li>' + li, 1)
        t = t.replace('</head>', BCSS + '</head>', 1); hp.write_text(t, encoding='utf-8')
    nb = 0
    for u, cz in Z['cards'].items():
        p = out/unquote(u).strip('/')/'index.html'; s = p.read_text(encoding='utf-8')
        if 'id="renew-boost"' in s: continue
        s = _imgs(s, cz.get('imgs', {}), u)
        qa = cz.get('faq', [])
        if qa:
            box = f'<section class="cp-faq" id="cp-faq"><h2>{E2(cz["faq_title"])}</h2>' + ''.join(f'<div class="qa-item"><h3><b class="q">Q{i}.</b> {E2(q)}</h3><p><b class="a">A{i}.</b> {E2(a)}</p></div>' for i, (q, a) in enumerate(qa, 1)) + '</section>\n      '
            a = '<section class="cv2-rel">'; assert s.count(a) == 1, (u, a); s = s.replace(a, box + a, 1)
            for m in list(LD.finditer(s)):
                if 'FAQPage' in m.group(1): s = s.replace(m.group(0), '', 1)
            ld = {'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [{'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in qa]}
            s = s.replace('</head>', '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False) + '</script></head>', 1)
        a = '</div></header>'; assert s.count(a) == 1, (u, '머리글'); s = s.replace(a, Z['header_link'] + a, 1)
        s = s.replace('</head>', BCSS + '</head>', 1); p.write_text(s, encoding='utf-8'); nb += 1
    print(f'[{sj["domain"]}] renew: 보강 — 홈 사진·섹션, 카드 쪽 {nb}쪽(사진·FAQ·머리글 링크)')
print(f'[{sj["domain"]}] renew: 홈 본문·카드 페이지 {n}쪽 다시 입힘')

# 홈·카드 6쪽 정리(순번·제목·개편 전 글 삭제) — renew/tidy.py
import runpy as _rp
_rp.run_path(str(R/"tidy.py"))["run"](out)
