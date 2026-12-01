#!/usr/bin/env python3
"""콘텐츠 가이드 형식 적용 도구 — 병원 사이트(static, 신세계안과식 개편을 마친 곳)의 카드 페이지·홈 글에
첫 문단(답)·그림(공식 사진 + 안내 그림)·자주 묻는 질문·관련 자료·작성/수정일을 넣는다. 방법: runbooks/CONTENT_V2_HOWTO.md
  python3 apply_cv2.py <public 폴더> <cv2.json>
멱등(이미 넣은 쪽은 건너뜀, 표식 id="cv2-css"). 글자 수와 그림 수를 쪽마다 찍는다(그림 500자당 1장쯤이 기준).
cv2.json: {"modified":"YYYY-MM-DD","copy_images":["guides/*.jpg","images_src/official/official-*.jpg"],"pages":[…]}
 카드 쪽: {"path":"/treatments/x/","type":"card","lead":["<strong>답 문장</strong> …","둘째 문단"],"replace":[["옛","새"]],
           "figs":[{"at":"c1","pos":"end"|"p1","src":"/images/…","w":1200,"h":675,"alt":"…","cap":"…","cls":""|"photo"|"photo sm"}],
           "faq_title":"…","faq":[["질문","답(50~300자)"]],"related":[["/주소/","이름"]]}
 홈:     {"path":"/","type":"home","replace":[["옛","새","all"]],"inserts":[{"before":"<h2 id=\\"s1\\">","html":"…"} 또는 {"after_re":"(…)","fig":{…}}]}
"""
import glob, html, json, re, shutil, sys
from pathlib import Path

pub = Path(sys.argv[1]); spec_path = Path(sys.argv[2]); spec = json.loads(spec_path.read_text(encoding='utf-8')); base = spec_path.parent
MOD = spec['modified']; y, m, d = MOD.split('-'); MOD_KO = f'{int(y)}년 {int(m)}월 {int(d)}일'
for pat in spec.get('copy_images', []):
    for f in sorted(glob.glob(str(base / pat))):
        (pub / 'images').mkdir(exist_ok=True); shutil.copy2(f, pub / 'images' / Path(f).name)

CSS = '''<style id="cv2-css">
.cv2-fig{margin:26px 0}.cv2-fig img{width:100%;height:auto;display:block;border-radius:12px}
.cv2-fig.photo img{max-width:640px;margin:0 auto}.cv2-fig.photo.sm img{max-width:460px}
.cv2-fig figcaption{font-size:.85rem;color:#5b6b78;text-align:center;margin-top:8px}
.cv2-faq{margin-top:34px}.cv2-faq h3{font-size:1.06rem;margin:20px 0 6px}.cv2-faq p{margin:0 0 4px}
.cv2-rel{margin-top:30px}.cv2-rel ul{margin:10px 0 0;padding-left:20px}.cv2-rel li{margin:6px 0}
</style>'''


def fig(f):
    assert f.get('alt') and f.get('cap'), f
    assert (pub / f['src'].lstrip('/')).is_file(), f"그림 파일 없음: {f['src']}"
    cls = ('cv2-fig ' + f.get('cls', '')).strip()
    return (f'<figure class="{cls}"><img src="{f["src"]}" width="{f["w"]}" height="{f["h"]}" alt="{html.escape(f["alt"], quote=True)}" loading="lazy" decoding="async">'
            f'<figcaption>{f["cap"]}</figcaption></figure>')


def once(t, old, new, name):
    assert t.count(old) == 1, f'{name}: "{old[:40]}" {t.count(old)}곳'
    return t.replace(old, new, 1)


def nchars(s):
    s = re.sub(r'<(script|style)\b.*?</\1>', '', s, flags=re.S)
    return len(re.sub(r'\s', '', html.unescape(re.sub(r'<[^>]+>', '', s))))


for pg in spec['pages']:
    p = pub / pg['path'].strip('/') / 'index.html'
    if not p.exists(): p = pub / (pg['path'].strip('/') + '.html')   # 확장자 없는 주소(/about → about.html)
    t = p.read_text(encoding='utf-8')
    if 'id="cv2-css"' in t:
        print(f"{pg['path']}: 이미 적용됨 — 건너뜀"); continue
    for r in pg.get('replace', []):
        if len(r) > 2 and r[2] == 'all':
            assert r[0] in t, f"{pg['path']} replace: {r[0][:40]}"; t = t.replace(r[0], r[1])
        else:
            t = once(t, r[0], r[1], pg['path'] + ' replace')
    if pg['type'] == 'card':
        if pg.get('lead'):
            mm = re.search(r'(<p class="cp-sub">.*?</p>)(.*?)(<nav class="cp-toc")', t, re.S); assert mm, pg['path'] + ' 머리글'
            t = t[:mm.end(1)] + '\n      ' + ''.join(f'<p>{x}</p>' for x in pg['lead']) + '\n      ' + t[mm.start(3):]
        mm = re.search(r'<p class="hubp-meta"><time datetime="([0-9-]+)">([^<]+)</time> · ', t); assert mm, pg['path'] + ' 날짜'
        t = t[:mm.start()] + f'<p class="hubp-meta">작성 <time datetime="{mm.group(1)}">{mm.group(2)}</time> · 수정 <time datetime="{MOD}">{MOD_KO}</time> · ' + t[mm.end():]
        for f in pg.get('figs', []):
            mm = re.search(r'<section id="' + f['at'] + r'">.*?</section>', t, re.S); assert mm, f"{pg['path']} {f['at']}"
            sec = mm.group(0)
            if f.get('pos', 'end') == 'end':
                sec2 = sec[:-len('</section>')] + fig(f) + '</section>'
            else:
                n = int(f['pos'][1:]); ends = [x.end() for x in re.finditer(r'</p>', sec)]; assert len(ends) >= n, f"{pg['path']} {f['at']} 문단 {n}"
                sec2 = sec[:ends[n - 1]] + fig(f) + sec[ends[n - 1]:]
            t = t[:mm.start()] + sec2 + t[mm.end():]
        add = ''
        if pg.get('faq'):
            for q, a in pg['faq']:
                assert 50 <= len(a) <= 300, f"{pg['path']} 답 길이 {len(a)}: {q}"
            add += f'<section class="cv2-faq" id="faq"><h2>{pg.get("faq_title", "자주 묻는 질문")}</h2>' + ''.join(f'<h3>Q. {q}</h3><p>{a}</p>' for q, a in pg['faq']) + '</section>'
        if pg.get('related'):
            assert 3 <= len(pg['related']) <= 5, pg['path'] + ' 관련 자료는 3~5개'
            for u, _ in pg['related']:
                assert (pub / u.strip('/') / 'index.html').is_file() or (pub / (u.strip('/') + '.html')).is_file(), f"{pg['path']} 관련 자료 주소 없음: {u}"
            add += '<section class="cv2-rel"><h2>관련 자료</h2><ul>' + ''.join(f'<li><a href="{u}">{n}</a></li>' for u, n in pg['related']) + '</ul></section>'
        if add:
            t = once(t, '<section class="cp-end">', add + '<section class="cp-end">', pg['path'] + ' 마무리 구역')
        mm = re.search(r'<div class="cp">.*?<p class="home-tags">', t, re.S); body = mm.group(0) if mm else ''
    else:
        for ins in pg.get('inserts', []):
            h = ins.get('html', '') + (fig(ins['fig']) if ins.get('fig') else '')
            if ins.get('before'):
                t = once(t, ins['before'], h + ins['before'], pg['path'] + ' insert')
            else:
                mm = re.search(ins['after_re'], t, re.S); assert mm, f"{pg['path']} after_re {ins['after_re'][:30]}"
                t = t[:mm.end(1)] + h + t[mm.end(1):]
        mm = re.search(r'<h2 id="s1">.*?</section>', t, re.S); body = mm.group(0) if mm else ''
    t = once(t, '</head>', CSS + '\n</head>', pg['path'] + ' head')
    p.write_text(t, encoding='utf-8')
    c = nchars(body); n = len(re.findall(r'<img\b', body)) + (1 if pg['type'] == 'card' else 0)
    print(f"{pg['path']}: 적용 — 본문 약 {c}자 · 그림 {n}장(카드 쪽은 맨 위 사진 포함) · {c // max(n, 1)}자당 1장")
print('끝')
