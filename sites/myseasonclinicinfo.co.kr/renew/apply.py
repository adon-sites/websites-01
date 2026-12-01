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
# 사진·renew.css: renew/assets 에 있으면 dist 로 복사(빌드가 dist 를 지우고 images 를 public/images 로 덮는 사이트 대비)
import shutil
A = R/'assets'
if A.exists():
    for f in A.rglob('*'):
        if f.is_file():
            d = out/f.relative_to(A); d.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(f, d)
LD = re.compile(r'<script type="application/ld\+json"[^>]*>(.*?)</script>', re.S)
def main_inner(t, new):
    a = t.index('<main'); a = t.index('>', a) + 1; b = t.index('</main>'); return t[:a] + new + t[b:]
# 홈
hp = out/'index.html'; t = hp.read_text(encoding='utf-8')
if H.get('keep_featured'):   # 원래 홈 카드 묶음(글로 이어지는 카드 6장)은 빌드 결과 그대로 맨 앞에
    a0 = t.index('<main'); a0 = t.index('>', a0) + 1
    mf = re.search(r'<section class="featured-section".*?</section>', t[a0:t.index('</main>')], re.S)
    t = main_inner(t, (mf.group(0) if mf else '') + H['main'])
else:
    t = main_inner(t, H['main'])
t = re.sub(r'<link rel="stylesheet" href="/renew\.css[^"]*">', '', t)
t = t.replace('</head>', f'<link rel="stylesheet" href="{H["css"]}"></head>', 1)
for m in list(LD.finditer(t)):
    if 'FAQPage' in m.group(1): t = t.replace(m.group(0), '', 1)
t = t.replace('</head>', H['faq_ld'] + '</head>', 1)
for m in LD.finditer(t):
    if '"ItemList"' in m.group(1) and H.get('items'):
        j = json.loads(m.group(1)); j['itemListElement'] = H['items']; j['numberOfItems'] = len(H['items'])
        t = t.replace(m.group(1), json.dumps(j, ensure_ascii=False), 1); break
hp.write_text(t, encoding='utf-8')
# 카드 페이지
kw = H['kw']; n = 0
for u, blk in C['pages'].items():
    p = out/unquote(u).strip('/')/'index.html'
    if not p.exists(): p = out/(unquote(u).strip('/')+'.html')
    if not p.exists(): print('renew: 없음', u); continue
    s = p.read_text(encoding='utf-8')
    s = re.sub(r'<article class="hubp">.*?</article>\s*', '', s, flags=re.S)
    s = re.sub(r'<style id="cardpost(?:-vars)?">.*?</style>', '', s, flags=re.S)
    s = s.replace('</head>', C['head'] + '</head>', 1)
    i = s.index('<body'); body = re.sub(r'<h1(\b[^>]*)>', r'<h2\1>', s[i:]).replace('</h1>', '</h2>'); s = s[:i] + body
    a = s.index('<main'); a = s.index('>', a) + 1; s = s[:a] + '\n' + blk + '\n' + s[a:]
    # hubp 제목과 같은 글자의 옛 제목(h1→h2 로 내린 것)은 지운다(페이지 안 중복 하나만)
    mt = re.search(r'<h1[^>]*>(.*?)</h1>', blk, re.S)
    if mt:
        e = a + len(blk) + 2; tx = re.sub(r'<[^>]+>', '', mt.group(1)).strip()
        s = s[:e] + re.sub(r'<h2\b[^>]*>\s*' + re.escape(tx) + r'\s*</h2>', '', s[e:], count=1)
    def kwt(m): v = m.group(2); return m.group(0) if v.startswith(kw) else m.group(1) + f'{kw}, ' + v + m.group(3)
    s = re.sub(r'(<title>)([^<]*)(</title>)', kwt, s, count=1)
    s = re.sub(r'(<meta property="og:title" content=")([^"]*)(")', kwt, s, count=1)
    p.write_text(s, encoding='utf-8'); n += 1
# 오시는 길 페이지에 구글 지도(renew/visit_map.json: page·after·html)
vm = R/'visit_map.json'
if vm.exists():
    V = json.loads(vm.read_text(encoding='utf-8'))
    p = out/unquote(V['page']).strip('/')/'index.html'
    if not p.exists(): p = out/(unquote(V['page']).strip('/')+'.html')
    if p.exists():
        s = p.read_text(encoding='utf-8')
        if 'id="contact-map"' not in s and V['after'] in s:
            s = s.replace(V['after'], V['after'] + V['html'], 1); p.write_text(s, encoding='utf-8')
# 카드 페이지 추가 수정(renew/card_extra.json): drop = 지울 태그 시작(같은 태그 닫힘까지), faq = 쪽별 추가 질문(기존 .faq 에 덧붙이거나 hubp 끝 앞에 새로)
ce = R/'card_extra.json'
if ce.exists():
    X = json.loads(ce.read_text(encoding='utf-8')); import html as _h
    def _drop(s, start):
        tag = re.match(r'<(\w+)', start).group(1)
        while start in s:
            i = s.index(start); j = i; d = 0
            for m in re.finditer(r'<(/?)' + tag + r'\b', s[i:]):
                d += -1 if m.group(1) else 1
                if d == 0: j = i + m.start(); break
            k = s.index('>', j) + 1; s = s[:i] + s[k:]
        return s
    for u in C['pages']:
        p = out/unquote(u).strip('/')/'index.html'
        if not p.exists(): p = out/(unquote(u).strip('/')+'.html')
        if not p.exists(): continue
        s = p.read_text(encoding='utf-8')
        if X.get('only_hubp') and '<article class="hubp"' in s:   # 카드 글만 남기고 그 쪽의 원래 본문은 지운다(사용자 지시가 있는 사이트만)
            a1 = s.index('<article class="hubp"'); e1 = s.index('</article>', a1) + len('</article>')
            while s.count('<article', a1, e1) > s.count('</article>', a1, e1): e1 = s.index('</article>', e1) + len('</article>')
            m1 = s.index('</main>', e1); s = s[:e1] + '\n' + s[m1:]
        for st in X.get('drop', []): s = _drop(s, st)
        for a, b in X.get('replace', []): s = s.replace(a, b)
        if X.get('css'):
            s = re.sub(r'<style id="renew-card-extra">.*?</style>', '', s, flags=re.S)
            s = s.replace('</head>', '<style id="renew-card-extra">' + X['css'] + '</style></head>', 1)
        ak = X.get('ask', {}).get(u)
        if ak and 'class="cp-ask"' not in s and '<section class="cp-end">' in s:
            box = f'<section class="cp-ask"><h2>{_h.escape(ak[0])}</h2><ul>' + ''.join(f'<li>{_h.escape(x)}</li>' for x in ak[1]) + '</ul></section>'
            s = s.replace('<section class="cp-end">', box + '<section class="cp-end">', 1)
        qa = X.get('faq', {}).get(u, [])
        if qa and 'data-renew-faq' not in s:
            det = ''.join(f'<details data-renew-faq><summary>{_h.escape(q)}<span aria-hidden="true">+</span></summary><p>{_h.escape(a)}</p></details>' for q, a in qa)
            if '<section class="faq">' in s:
                i = s.index('<section class="faq">'); j = s.index('</section>', i); s = s[:j] + det + s[j:]
            else:
                new = f'<section class="faq" style="max-width:860px;margin:40px auto 0;padding:0 20px"><h2>{X.get("faq_title","자주 묻는 질문")}</h2>{det}</section>'
                s = s.replace('<section class="cp-end">', new + '<section class="cp-end">', 1)
            i = s.index('<section class="faq"'); j = s.index('</section>', i); blk = s[i:j]
            pairs = [(re.sub(r'<[^>]+>', '', a).strip(), re.sub(r'<[^>]+>', '', b).strip()) for a, b in re.findall(r'<summary>(.*?)</summary>\s*<p>(.*?)</p>', re.sub(r'<span aria-hidden="true">.*?</span>', '', blk), re.S)]
            for m in list(LD.finditer(s)):
                if 'FAQPage' in m.group(1): s = s.replace(m.group(0), '', 1)
            ld = {'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [{'@type': 'Question', 'name': _h.unescape(q), 'acceptedAnswer': {'@type': 'Answer', 'text': _h.unescape(a)}} for q, a in pairs]}
            s = s.replace('</head>', '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False) + '</script></head>', 1)
        p.write_text(s, encoding='utf-8')
cvs = R/'cv2'/'cv2.json'   # 콘텐츠 가이드 형식(CONTENT_V2): 빌드 결과에 첫 문단·그림·질문·관련 자료를 넣는다
if cvs.exists():
    import subprocess
    r = subprocess.run([sys.executable, str(R/'cv2'/'apply_cv2.py'), str(out), str(cvs)], capture_output=True, text=True)
    print(r.stdout.strip(), r.stderr[-400:] if r.returncode else '')
    if r.returncode: sys.exit('cv2 적용 실패')
print(f'[{sj["domain"]}] renew: 홈 본문·카드 페이지 {n}쪽 다시 입힘')
