#!/usr/bin/env python3
"""renew/cards6.py — 빌드 맨 끝(site.json build)에서 실행. renew/cards6.json 대로 홈 카드 구역과 카드 6쪽만 고친다(2026-12-09 사용자 지시).
- 홈: 카드 6장 제목을 새 이름으로, 카드 아래 설명 글·작은 병원명·더 읽기 삭제, 카드 사진 alt, 카드 목록 구조화 데이터 이름, 관련 자료·부위 표의 카드 이름.
- 카드 쪽: 제목(h1·title·og)·설명(description)·위쪽 카드 6장 이름·본문(첫 문단~맺음 구역)·질문(Q1./A1., + 버튼 없음)·관련 자료를 새 주제로 바꾼다.
  원내 사진(실사진)은 그 쪽에 있던 것을 그대로 다시 쓴다. 안내 그림은 renew/cards6_assets/ 의 새 그림.
글(/journal 의 다른 글)·목록·주소는 건드리지 않는다. 표준 라이브러리만, 멱등(표식 id="cards6")."""
import html, json, re, shutil
from pathlib import Path
site = Path(__file__).resolve().parent.parent
sj = json.loads((site/'site.json').read_text(encoding='utf-8')); out = site/sj['dist']
R = site/'renew'; Z = json.loads((R/'cards6.json').read_text(encoding='utf-8')); E = html.escape; CARDS = Z['cards']
for f in (R/'cards6_assets').rglob('*'):
    if f.is_file():
        d = out/f.relative_to(R/'cards6_assets'); d.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(f, d)
LD = re.compile(r'(<script type="application/ld\+json"[^>]*>)(.*?)(</script>)', re.S)
CSS = ('<style id="cards6">.faq.q6 h3{font-size:1.06rem;margin:20px 0 6px}.faq.q6 p{margin:0 0 4px}'
       '.featured-card .card-excerpt{display:none}</style>')
TITLE = {c['url']: c['title'] for c in CARDS}; ALT = {c['url']: c['alt'] for c in CARDS}


def sub1(pat, rep, s, name, flags=re.S):
    s2, k = re.subn(pat, rep, s, count=1, flags=flags); assert k == 1, name; return s2


# ---------- 홈 ----------
hp = out/'index.html'; t = hp.read_text(encoding='utf-8')
if 'id="cards6"' not in t:
    a = t.index('<section class="featured-section"'); b = t.index('</section>', a); f = t[a:b]
    for c in CARDS:
        u = re.escape(c['url'])
        f = sub1(r'(<h2><a href="' + u + r'">)[^<]*(</a></h2>)', lambda m: m.group(1) + E(c['title']) + m.group(2), f, 'home h2 ' + c['url'])
        f = sub1(r'(<a class="featured-thumb" href="' + u + r'"><img alt=")[^"]*(")', lambda m: m.group(1) + E(c['alt']) + m.group(2), f, 'home alt ' + c['url'])
    f, k = re.subn(r'<p class="card-excerpt">.*?</p>', '', f, flags=re.S); assert k == len(CARDS), ('excerpt', k)
    # 2026-12-09 17:14 사용자 "홈카드에 작은글씨 업체명빼고 더읽기 빼자": 카드 제목만 남긴다
    f, k = re.subn(r'<p class="card-meta">.*?</p>', '', f, flags=re.S); assert k == len(CARDS), ('meta', k)
    f, k = re.subn(r'<a class="card-more"[^>]*>.*?</a>', '', f, flags=re.S); assert k == len(CARDS), ('more', k)
    t = t[:a] + f + t[b:]
    # 관련 자료 구역의 카드 이름
    a = t.index('<section class="refs"'); b = t.index('</section>', a); r = t[a:b]
    for c in CARDS:
        r = re.sub(r'(<a href="' + re.escape(c['url']) + r'">)[^<]*(</a>)', lambda m: m.group(1) + E(c['title']) + m.group(2), r)
    t = t[:a] + r + t[b:]
    # 부위 표의 카드 이름
    for old, new in Z.get('home_replace', []):
        assert t.count(old) == 1, ('home_replace', old); t = t.replace(old, new, 1)
    # 홈 소제목: 짧은 이름형 + 순번(규칙 45·46), 목차도 같은 이름으로
    for i, (sid, nm) in enumerate(Z.get('home_heads', []), 1):
        t = sub1(r'(<h2 id="' + sid + r'">)[^<]*(</h2>)', lambda m: m.group(1) + f'{i}. ' + E(nm) + m.group(2), t, 'home h2 ' + sid)
        t = sub1(r'(<li><a href="#' + sid + r'">)[^<]*(</a></li>)', lambda m: m.group(1) + E(nm) + m.group(2), t, 'home toc ' + sid)
    # 카드 목록 구조화 데이터 이름
    done = False
    for m in LD.finditer(t):
        if '"ItemList"' in m.group(2):
            j = json.loads(m.group(2))
            for it in j['itemListElement']:
                p = '/' + it['url'].split('/', 3)[3]
                assert p in TITLE, p; it['name'] = TITLE[p]
            t = t.replace(m.group(2), json.dumps(j, ensure_ascii=False), 1); done = True; break
    assert done, 'ItemList'
    hp.write_text(t.replace('</head>', CSS + '</head>', 1), encoding='utf-8')

# ---------- 카드 6쪽 ----------
n = 0
for c in CARDS:
    p = out/c['url'].strip('/')/'index.html'; s = p.read_text(encoding='utf-8')
    if 'id="cards6"' in s: continue
    # 본문
    a = s.index('<p class="cp-sub">'); b = s.index('<div class="cp-btns">')
    mph = re.search(r'<figure class="cv2-fig photo real">.*?</figure>', s[a:b], re.S); photo = mph.group(0) if mph else ''
    g = c['guide']
    gfig = (f'<figure class="cv2-fig"><img src="/images/{g["name"]}.jpg" width="1200" height="675" alt="{E(c["guide_alt"])}" loading="lazy" decoding="async">'
            f'<figcaption>{E(c["guide_cap"])}</figcaption></figure>')
    assert (out/'images'/(g['name'] + '.jpg')).is_file(), g['name']
    toc = ''.join(f'<li><a href="#c{i}">{E(x["h"])}</a></li>' for i, x in enumerate(c['secs'], 1))
    secs = ''
    for i, x in enumerate(c['secs'], 1):
        ps = [f'<p>{E(y)}</p>' for y in x['p']]
        if x.get('fig') == 'photo' and photo: ps.insert(1, photo)
        body = ''.join(ps) + ('<ul>' + ''.join(f'<li>{E(y)}</li>' for y in x['ul']) + '</ul>' if x.get('ul') else '')
        if x.get('fig') == 'guide': body += gfig
        secs += f'\n      <section id="c{i}"><h2><span>{i:02d}</span>{E(x["h"])}</h2>{body}</section>'
    ask = '<section class="cp-ask"><h2>상담 전에 확인해 두면 좋은 질문</h2><ul>' + ''.join(f'<li>{E(y)}</li>' for y in c['ask']) + '</ul></section>'
    faq = ('<section class="faq q6" id="faq" style="max-width:860px;margin:40px auto 0;padding:0 20px"><h2>자주 묻는 질문</h2>'
           + ''.join(f'<h3>Q{i}. {E(q)}</h3><p>A{i}. {E(an)}</p>' for i, (q, an) in enumerate(c['faq'], 1)) + '</section>')
    rel = '<section class="cv2-rel"><h2>관련 자료</h2><ul>' + ''.join(f'<li><a href="{u}">{E(nm)}</a></li>' for u, nm in c['related']) + '</ul></section>'
    end = f'<section class="cp-end"><h2>{E(c["end"][0])}</h2><p>{E(c["end"][1])}</p></section>'
    new = (f'<p class="cp-sub">{E(c["sub"])}</p>\n      ' + ''.join(f'<p>{x}</p>' for x in c['lead'])
           + f'\n      <nav class="cp-toc" aria-label="이 글에서 보실 내용"><strong>이 글에서 보실 내용</strong><ol>{toc}</ol></nav>' + secs
           + '\n      ' + ask + faq + rel + end + '\n\n      ')
    s = s[:a] + new + s[b:]
    # 제목·위쪽 카드 6장 이름
    s = sub1(r'(<article class="hubp"[^>]*>.*?<h1>)[^<]*(</h1>)', lambda m: m.group(1) + E(c['title']) + m.group(2), s, 'h1 ' + c['url'])
    s = sub1(r'(<figure class="hubp-fig"><img src="[^"]*" width="\d+" height="\d+" alt=")[^"]*(")', lambda m: m.group(1) + E(c['alt']) + m.group(2), s, 'fig alt ' + c['url'])
    for o in CARDS:
        s = sub1(r'(<a class="hubp-card" href="' + re.escape(o['url']) + r'">\s*<img src="[^"]*" width="\d+" height="\d+" alt=")[^"]*(".*?<h4>)[^<]*(</h4>)',
                 lambda m: m.group(1) + E(o['alt']) + m.group(2) + E(o['title']) + m.group(3), s, 'grid ' + o['url'])
    # 머리(제목·설명)
    s = sub1(r'(<title>)[^<]*(</title>)', lambda m: m.group(1) + E(c['head_title']) + m.group(2), s, 'title')
    for prop in ('og:title', 'twitter:title'):
        s = re.sub(r'(<meta (?:property|name)="' + prop + r'" content=")[^"]*(")', lambda m: m.group(1) + E(c['head_title']) + m.group(2), s, count=1)
    s = sub1(r'(<meta name="description" content=")[^"]*(")', lambda m: m.group(1) + E(c['desc']) + m.group(2), s, 'desc')
    for prop in ('og:description', 'twitter:description'):
        s = re.sub(r'(<meta (?:property|name)="' + prop + r'" content=")[^"]*(")', lambda m: m.group(1) + E(c['desc']) + m.group(2), s, count=1)
    for prop in ('og:image:alt', 'twitter:image:alt'):
        s = re.sub(r'(<meta (?:property|name)="' + prop + r'" content=")[^"]*(")', lambda m: m.group(1) + E(c['alt']) + m.group(2), s, count=1)
    # 구조화 데이터: 글 제목·설명, 질문
    for m in list(LD.finditer(s)):
        raw = m.group(2)
        if 'FAQPage' in raw: s = s.replace(m.group(0), '', 1); continue
        try: j = json.loads(raw)
        except Exception: continue
        ch = False
        for node in (j.get('@graph') if isinstance(j, dict) and '@graph' in j else [j]):
            if isinstance(node, dict) and node.get('@type') in ('BlogPosting', 'Article', 'MedicalWebPage', 'WebPage') and 'headline' in node:
                node['headline'] = c['title']; ch = True
                if 'description' in node: node['description'] = c['desc']
            if isinstance(node, dict) and isinstance(node.get('primaryImageOfPage'), dict) and 'caption' in node['primaryImageOfPage']:
                node['primaryImageOfPage']['caption'] = c['alt']; ch = True
        if ch: s = s.replace(raw, json.dumps(j, ensure_ascii=False), 1)
    ld = {'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [{'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': an}} for q, an in c['faq']]}
    s = s.replace('</head>', '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False) + '</script>' + CSS + '</head>', 1)
    p.write_text(s, encoding='utf-8'); n += 1
print(f'[{sj["domain"]}] cards6: 홈 카드 6장 · 카드 쪽 {n}쪽')
