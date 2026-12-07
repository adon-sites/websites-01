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
cv4 = R/'cardv4'   # 새 홈 카드(카드 v4, 사용자 12-01 21:25)
if (cv4/'apply.py').exists():
    import subprocess, glob
    spec = [x for x in glob.glob(str(cv4/'*.json'))][0]
    r = subprocess.run([sys.executable, str(cv4/'apply.py'), str(out), spec, str(cv4)], capture_output=True, text=True)
    print(r.stdout.strip(), r.stderr[-400:] if r.returncode else '')
    if r.returncode: sys.exit('카드 v4 실패')
# 보강(renew/boost.json, 2026-12-04): 홈 한 줄 요약 상세 · 홈 섹션 추가 · 카드 쪽 요약 상자와 섹션 추가 · 카드 쪽 오른쪽 위 전화번호 → '청주치과'(홈). 멱등.
bz = R/'boost.json'
if bz.exists():
    import html as _h2
    Z = json.loads(bz.read_text(encoding='utf-8')); E2 = _h2.escape
    BCSS = ('<style id="renew-boost">.rv .tldr ul{margin:10px 0 0;padding-left:1.3em;list-style:disc}.rv .tldr li{margin:5px 0;font-weight:400}'
            '.cp-sum{margin:22px 0;padding:18px 22px;border:1px solid #dce3eb;border-left:5px solid #1c4b77;border-radius:10px;background:#f5f7fa}'
            '.faq .qa-item{background:#fff;border-bottom:1px solid #dce3ed;padding:18px 20px}.faq .qa-item h3{font-size:16px;font-weight:600;color:#243d55;margin:0 0 8px}.faq .qa-item p{margin:0;font-size:16px}.faq .qa-item b.q{color:#457497;margin-right:4px}.faq .qa-item b.a{color:#1c4b77;margin-right:4px}.home-map.cp-map{margin:26px 0 22px}'
            '.cp-sum strong{display:block;color:#1c4b77;margin-bottom:6px}.cp-sum ul{margin:0;padding-left:1.3em;list-style:disc}.cp section[id^=c] ul{list-style:disc;padding-left:1.3em}.cp-sum li{margin:5px 0}</style>')
    # 홈
    t = hp.read_text(encoding='utf-8')
    if 'id="renew-boost"' not in t:
        hz = Z['home']; sm = hz['sum']
        new_tl = ('<section class="tldr" aria-label="한 줄 요약"><h2>한 줄 요약</h2><p>' + E2(sm['line']) + '</p><ul>' + ''.join(f'<li>{E2(x)}</li>' for x in sm['items']) + '</ul></section>')
        t, k = re.subn(r'<section class="tldr" aria-label="한 줄 요약">.*?</section>', lambda m: new_tl, t, count=1, flags=re.S); assert k == 1, '홈 요약 자리'
        for it in hz.get('into', []):
            a = f'<h2 id="{it["before_id"]}">'; assert t.count(a) == 1, a; t = t.replace(a, it['html'] + '\n' + a, 1)
        n0 = len(re.findall(r'<h2 id="s\d+">', t))
        for i, sc in enumerate(hz.get('sections', [])):
            sid = f's{n0 + 1 + i}'; a = f'<h2 id="{sc["before_id"]}">'; assert t.count(a) == 1, a
            t = t.replace(a, f'<h2 id="{sid}">{E2(sc["title"])}</h2>\n{sc["html"]}\n' + a, 1)
            li = f'<li><a href="#{sc["before_id"]}">'; assert t.count(li) == 1, li
            t = t.replace(li, f'<li><a href="#{sid}">{E2(sc["title"])}</a></li>' + li, 1)
        t = t.replace('</head>', BCSS + '</head>', 1); hp.write_text(t, encoding='utf-8')
    # 카드 쪽
    hd = Z.get('header'); nb = 0
    for u, cz in Z['cards'].items():
        p = out/unquote(u).strip('/')/'index.html'
        if not p.exists(): p = out/(unquote(u).strip('/')+'.html')
        s = p.read_text(encoding='utf-8')
        if 'id="renew-boost"' in s: continue
        box = '<div class="cp-sum"><strong>한 줄 요약</strong><ul>' + ''.join(f'<li>{E2(x)}</li>' for x in cz['sum']) + '</ul></div>'
        a = '<nav class="cp-toc"'; assert s.count(a) == 1, (u, a); s = s.replace(a, box + '\n      ' + a, 1)
        i0 = s.index('<nav class="cp-toc"'); i1 = s.index('</ol></nav>', i0); n0 = len(re.findall(r'<li><a href="#c\d+">', s[i0:i1]))
        secs = ''; lis = ''
        for k, (title, ps, ul, tail) in enumerate(cz['secs']):
            cid = n0 + 1 + k
            body = ''.join(f'<p>{E2(x)}</p>' for x in ps) + ('<ul>' + ''.join(f'<li>{E2(x)}</li>' for x in ul) + '</ul>' if ul else '') + ''.join(f'<p>{E2(x)}</p>' for x in tail)
            secs += f'<section id="c{cid}"><h2><span>{cid:02d}</span>{E2(title)}</h2>{body}</section>\n      '
            lis += f'<li><a href="#c{cid}">{E2(title)}</a></li>'
        s = s[:i1] + lis + s[i1:]
        a = '<section class="cp-ask">'; assert s.count(a) == 1, (u, a); s = s.replace(a, secs + a, 1)
        if hd:
            s, k = re.subn(hd['from_re'], hd['to'], s, count=1); assert k == 1, (u, '머리글 전화번호')
        # 자주 궁금해하시는 내용: + 버튼 없이 답을 바로 보이게, Q·A 표기와 순번(사용자 12-04)
        f0 = s.index('<section class="faq"'); f1 = s.index('</section>', f0); blk = s[f0:f1]; cnt = [0]
        def _qa(m):
            cnt[0] += 1; q = re.sub(r'<span aria-hidden="true">.*?</span>', '', m.group(1)).strip()
            return f'<div class="qa-item"><h3><b class="q">Q{cnt[0]}.</b> {q}</h3><p><b class="a">A{cnt[0]}.</b> {m.group(2).strip()}</p></div>'
        blk = re.sub(r'<details[^>]*>\s*<summary>(.*?)</summary>\s*<p>(.*?)</p>\s*</details>', _qa, blk, flags=re.S); assert cnt[0] and '<details' not in blk, (u, 'FAQ')
        s = s[:f0] + blk + s[f1:]
        # 구글 지도: 맨 위(카드 목록 아래)에서 전화 상담 버튼 바로 위로 옮김(사용자 12-04)
        mm = re.search(r'\s*<div class="home-map">.*?</div>', s, re.S); bt = '<div class="cp-btns">'
        assert mm and s.count(bt) == 1, (u, '지도/버튼'); mp = mm.group(0).strip(); s = s.replace(mm.group(0), '', 1)
        s = s.replace(bt, mp.replace('<div class="home-map">', '<div class="home-map cp-map">', 1) + '\n      ' + bt, 1)
        s = s.replace('</head>', BCSS + '</head>', 1); p.write_text(s, encoding='utf-8'); nb += 1
    print(f'[{sj["domain"]}] renew: 보강 — 홈 요약·섹션, 카드 쪽 {nb}쪽')
print(f'[{sj["domain"]}] renew: 홈 본문·카드 페이지 {n}쪽 다시 입힘')

# 홈·카드 6쪽 정리(순번·제목·개편 전 글 삭제·겹치는 그림) — renew/tidy.py
import runpy as _rp
_rp.run_path(str(R/"tidy.py"))["run"](out)
