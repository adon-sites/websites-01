#!/usr/bin/env python3
"""renew/boost.py — renew/apply.py 뒤에 실행(site.json build). renew/boost.json 대로 홈·카드 쪽을 보강한다. 표준 라이브러리만, 멱등.
- 사진: renew/boost_assets/ → dist/. 기존 그림(src)을 원내 사진으로 바꾸거나(imgs) 섹션 끝에 사진을 넣는다(photos). 실사진 아래 설명 글은 넣지 않는다.
- 홈: 섹션 추가(목차 포함). 카드 쪽: 마지막 번호 섹션 뒤에 섹션 추가(목차 포함)."""
import html, json, re, shutil
from pathlib import Path
from urllib.parse import unquote
site = Path(__file__).resolve().parent.parent
sj = json.loads((site/'site.json').read_text(encoding='utf-8')); out = site/sj['dist']
R = site/'renew'; Z = json.loads((R/'boost.json').read_text(encoding='utf-8')); E = html.escape
for f in (R/'boost_assets').rglob('*'):
    if f.is_file():
        d = out/f.relative_to(R/'boost_assets'); d.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(f, d)
CSS = ('<style id="renew-boost">.cv2-fig.photo.real{display:flow-root}.cv2-fig.photo.real img{max-width:820px;width:100%;height:auto;margin:0 auto;display:block;border-radius:12px}'
       '.cp section[id^=c] ul{list-style:disc;padding-left:1.3em}</style>')
def fig(p): return f'<figure class="cv2-fig photo real"><img src="{p["src"]}" width="{p.get("w",1200)}" height="{p.get("h",800)}" alt="{E(p["alt"])}" loading="lazy" decoding="async"></figure>'
def imgs(s, mp, u):
    for old, nw in (mp or {}).items():
        pat = re.escape(old) if old.startswith('/') else r'[^"]*/' + re.escape(old)
        s, k = re.subn(r'<figure class="cv2-fig[^"]*">\s*<img src="' + pat + r'"[^>]*>.*?</figure>', lambda m: fig(nw), s, count=1, flags=re.S)
        assert k == 1, (u, old)
    return s
def page(u):
    u = unquote(u).strip('/')
    for c in ([u + '/index.html', u + '.html'] if u else ['index.html']):
        if (out/c).is_file(): return out/c
    raise SystemExit(f'boost: 쪽 없음 {u}')
# 홈
hz = Z.get('home')
if hz:
    p = page('/'); t = p.read_text(encoding='utf-8')
    if 'id="renew-boost"' not in t:
        t = imgs(t, hz.get('imgs'), '/')
        for ph in hz.get('photos', []):
            a = f'<h2 id="{ph["before_id"]}">'; assert t.count(a) == 1, a; t = t.replace(a, fig(ph) + '\n' + a, 1)
        n0 = len(re.findall(r'<h2 id="s\d+">', t))
        for i, sc in enumerate(hz.get('sections', [])):
            sid = f's{n0 + 1 + i}'; a = f'<h2 id="{sc["before_id"]}">'; assert t.count(a) == 1, a
            t = t.replace(a, f'<h2 id="{sid}">{E(sc["title"])}</h2>\n{sc["html"]}\n' + a, 1)
            li = f'<li><a href="#{sc["before_id"]}">'; assert t.count(li) == 1, li
            t = t.replace(li, f'<li><a href="#{sid}">{E(sc["title"])}</a></li>' + li, 1)
        p.write_text(t.replace('</head>', CSS + '</head>', 1), encoding='utf-8')
nb = 0
for u, cz in Z.get('cards', {}).items():
    p = page(u); s = p.read_text(encoding='utf-8')
    if 'id="renew-boost"' in s: continue
    s = imgs(s, cz.get('imgs'), u)
    ids = [int(x) for x in re.findall(r'<section id="c(\d+)">', s)]; last = max(ids)
    a0 = s.index(f'<section id="c{last}">'); a1 = s.index('</section>', a0) + len('</section>')
    secs = ''; lis = ''
    for k, sc in enumerate(cz.get('secs', [])):
        cid = last + 1 + k; title, ps, ul, tail = sc[:4]
        body = ''.join(f'<p>{E(x)}</p>' for x in ps) + ('<ul>' + ''.join(f'<li>{E(x)}</li>' for x in ul) + '</ul>' if ul else '') + ''.join(f'<p>{E(x)}</p>' for x in tail)
        if len(sc) > 4 and sc[4]: body += fig(sc[4])
        secs += f'\n      <section id="c{cid}"><h2><span>{cid:02d}</span>{E(title)}</h2>{body}</section>'
        lis += f'<li><a href="#c{cid}">{E(title)}</a></li>'
    s = s[:a1] + secs + s[a1:]
    i0 = s.index('<nav class="cp-toc"'); i1 = s.index('</ol></nav>', i0); s = s[:i1] + lis + s[i1:]
    p.write_text(s.replace('</head>', CSS + '</head>', 1), encoding='utf-8'); nb += 1
print(f'[{sj["domain"]}] boost: 홈 {"보강" if hz else "-"} · 카드 쪽 {nb}쪽')
