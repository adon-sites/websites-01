#!/usr/bin/env python3
"""home_v3_hook.py — 병원 사이트 홈·홈 카드 6쪽 보강(빌드 출력에만, 멱등). 설정 tools/deploy/home_v3.json 에 있는 도메인만.
2026-12-11 사용자 지시(가이드 skincareplus.co.kr):
  ① 홈 '한 줄 요약' 바로 아래 전화 상담·위치 보기 링크
  ② 홈 왼쪽 '이 글의 순서' 바로 아래 상자 2개: 진료시간 · 오시는 길(전화번호 배너 포함)
  ③ 홈·카드 6쪽 본문 소제목을 '키워드 : 문장' 형식으로(띄어 쓴 키워드와 붙여 쓴 키워드를 번갈아, 질문은 '?', 문장은 '.')
홈과 홈 카드 6쪽만 고친다. 글 쪽(/journal/ 등)은 건드리지 않는다.
usage: home_v3_hook.py <sites/<도메인>> [--dry]"""
import html, json, re, sys
from pathlib import Path

site = Path(sys.argv[1]).resolve(); DRY = '--dry' in sys.argv
sj = json.loads((site / 'site.json').read_text(encoding='utf-8')); D = sj['domain']
cfg = json.loads((Path(__file__).resolve().parent / 'home_v3.json').read_text(encoding='utf-8'))['sites'].get(D)
if not cfg: sys.exit(0)
OUT = site / sj['dist']; KW, KS = cfg['kw'], cfg['kw_sp']
MARK = '<!--hv3-->'
log = {'links': 0, 'boxes': 0, 'h2': 0, 'h2_skip': [], 'pages': 0}

def text(s): return html.unescape(re.sub(r'<[^>]+>', '', s)).strip()

def punct(t):
    t = t.rstrip(' .。')
    if t.endswith('?'): return t
    if t.endswith('요'): return t + '?'
    if t.endswith('다'): return t + '.'
    return t

def strip_kw(t):
    """앞 번호·이미 붙은 키워드를 떼어 낸다. 키워드 뒤에 조사가 바로 붙은 경우(예: '청담동피부과에서 …')는 None."""
    t = re.sub(r'^\s*\d{1,2}\s*[.)]\s*', '', t).strip()
    for k in sorted({KW, KS}, key=len, reverse=True):
        if t.startswith(k):
            rest = t[len(k):]
            m = re.match(r'^\s*[:,·]\s*|^\s+', rest)
            if m: return rest[m.end():].strip()
            if rest == '': return None
            m = re.match(r'^(에서|에|의|가|이|는|은|를|을)\s+', rest)   # '질필러가 맞지 않는 경우' → '맞지 않는 경우'
            if m: return rest[m.end():].strip()
            return None
    return t

def fmt(inner, i):
    """h2 안쪽 html → 새 안쪽 html. <span>NN</span> 같은 번호 표식은 그대로 둔다."""
    lead = ''
    m = re.match(r'^(\s*<span[^>]*>\s*\d{1,2}\s*</span>)', inner)
    if m: lead, inner = m.group(1), inner[m.end():]
    t = text(inner)
    if not t: return None
    if ' : ' in t:
        l, r = t.split(' : ', 1)
        if l.replace(' ', '') != KW.replace(' ', ''): return None
        t = r
    body = strip_kw(t)
    if body is None or not body: log['h2_skip'].append(t); return None
    k = KS if i % 2 == 0 else KW
    return lead + html.escape(f'{k} : {punct(body)}', quote=False)

def rewrite_h2(seg):
    n = [0]
    def rep(m):
        new = fmt(m.group(2), n[0])
        if new is None: return m.group(0)
        n[0] += 1; log['h2'] += 1
        return m.group(1) + new + '</h2>'
    return re.sub(r'(<h2\b[^>]*>)(.*?)</h2>', rep, seg, flags=re.S)

def home_facts(t):
    c = re.search(r'<section class="section tint home-contact".*?</section>', t, re.S)
    if not c: return None
    c = c.group(0)
    hours = re.search(r'<h3>진료시간</h3>\s*<dl class="dl">(.*?)</dl>', c, re.S)
    addr = re.search(r'<h3[^>]*>주소[^<]*</h3>\s*<dl class="dl">(.*?)</dl>', c, re.S)
    tel = re.search(r'href="tel:([0-9+]+)"[^>]*>(?:<small>[^<]*</small>)?(?:<strong>)?([0-9][0-9\-]+)', c)
    mp = re.search(r'<a class="cta"[^>]*href="(https?://[^"]*(?:naver\.me|map\.naver|place\.naver|map\.kakao|kko\.to)[^"]*)"', c)
    if not (hours and addr and tel): return None
    a = dict((text(k), text(v)) for k, v in re.findall(r'<dt>(.*?)</dt>\s*<dd>(.*?)</dd>', addr.group(1), re.S))
    road = a.get('도로명') or a.get('주소') or ''
    near = next((a[k] for k in ('찾기', '지하철', '위치', '지역') if k in a), '')
    return {'hours': hours.group(1), 'road': road, 'near': near, 'tel': tel.group(1), 'tel_s': tel.group(2), 'map': mp.group(1) if mp else ''}

CSS = ('<style id="hv3-css">.hv3-links{display:flex;flex-wrap:wrap;gap:10px;margin:14px 0 6px}'
       '.hv3-links a{display:inline-flex;align-items:center;gap:6px;padding:10px 18px;border-radius:999px;font-weight:700;font-size:.95rem;text-decoration:none;border:1px solid var(--brand,#333);color:var(--brand,#333);background:#fff}'
       '.hv3-links a.hv3-tel{background:var(--brand,#333);color:#fff}'
       '.home-article .toc .hv3-info{margin:16px 0 0;display:grid;gap:12px}'
       '.hv3-box{border:1px solid var(--line,#e5e5e5);border-radius:12px;padding:12px 12px 10px;background:#fff}'
       '.hv3-box b{display:block;font-size:.88rem;margin:0 0 6px;color:var(--ink,#222)}'
       '.hv3-box dl{margin:0;font-size:.8rem;line-height:1.45}'
       '.hv3-box dt{color:var(--ink-2,#666);font-weight:700;margin:6px 0 0}.hv3-box dt:first-child{margin-top:0}.hv3-box dd{margin:0;color:var(--ink,#222)}'
       '.hv3-box p{margin:0 0 6px;font-size:.8rem;line-height:1.5;color:var(--ink-2,#555)}'
       '.hv3-box a.hv3-banner{display:block;margin:8px 0 0;padding:9px 10px;border-radius:10px;background:var(--brand,#333);color:#fff;text-decoration:none;text-align:center;font-weight:800;font-size:.86rem;line-height:1.3;white-space:nowrap;letter-spacing:-.01em}'
       '.hv3-box a.hv3-banner small{display:block;font-weight:600;font-size:.72rem;opacity:.85}'
       '.hv3-box a.hv3-map{display:inline-block;margin:2px 0 0;font-size:.78rem;color:var(--brand,#333)}'
       '@media(min-width:1440px){html body .home-article .wrap{grid-template-columns:250px minmax(0,1060px)}html body .home-article .wrap>.toc{font-size:.92rem}}'
       '@media(min-width:1720px){html body .home-article .wrap{grid-template-columns:250px minmax(0,1060px) 250px}}'
       '@media(max-width:1439px){.home-article .toc .hv3-info{display:none}}</style>')

STOP = re.compile(r'관련 정보|같은 주제|오시는 길|진료시간|진료 시간|병원 안내|의료정보 안내|참고 자료|관련 자료|관련 글|함께 읽|최근 안내 글|질문별로 먼저|한 줄 요약|생각하고 계신다면|고민하신다면')

def rewrite_main_h2(seg, clinic):
    n = [0]
    def rep(m):
        t = text(m.group(2))
        if STOP.search(t) or (clinic and t.startswith(clinic) and ' : ' not in t): return m.group(0)
        new = fmt(m.group(2), n[0])
        if new is None: return m.group(0)
        n[0] += 1; log['h2'] += 1
        return m.group(1) + new + '</h2>'
    return re.sub(r'(<h2\b[^>]*>)(.*?)</h2>', rep, seg, flags=re.S)

def clinic_name(t):
    m = re.search(r'<meta property="og:site_name" content="[^"|]*\|\s*([^"]+)"', t)
    return m.group(1).strip() if m else ''

def other_home(t, f):
    """home-article 틀이 아닌 홈. 더안청담(gd 틀): 요약 아래 링크 + 본문 소제목(왼쪽 상자는 이미 있음). 옛 틀: 소제목만."""
    cl = clinic_name(t)
    g = re.search(r'<div class="gd-body">.*?(?=<section class="section|</main>)', t, re.S)
    if g:
        seg = g.group(0)
        tel = re.search(r'href="tel:([0-9+]+)"[^>]*>\s*(?:<b>)?([0-9][0-9\-]+)', t)
        mp = re.search(r'href="(https?://map\.naver\.com/[^"]+|https?://naver\.me/[^"]+)"', t)
        if False and tel and '<!-- /hg:sum -->' in seg:   # 12-11 22:51: 소개 칸에 전화·오시는 길 버튼이 이미 있어 넣지 않음
            links = (f'<p class="hv3-links"><a class="hv3-tel" href="tel:{tel.group(1)}">전화 상담 {tel.group(2)}</a>'
                     + (f'<a class="hv3-mapl" href="{mp.group(1)}" target="_blank" rel="noopener">위치 보기</a>' if mp else '') + '</p>')
            seg = seg.replace('<!-- /hg:sum -->', '<!-- /hg:sum -->' + links, 1); log['links'] += 1
        seg = rewrite_main_h2(seg, cl)
        t = t.replace(g.group(0), seg, 1)
    else:
        m = re.search(r'<main.*?</main>', t, re.S)
        if not m: return t
        mm = m.group(0)
        # 대표 카드·최근 글 목록의 제목은 그대로
        keep = {}
        def hold(x):
            k = f'@@HV3KEEP{len(keep)}@@'; keep[k] = x.group(0); return k
        mm2 = re.sub(r'<section class="(?:featured-section|home-latest)[^"]*".*?</section>', hold, mm, flags=re.S)
        mm2 = rewrite_main_h2(mm2, cl)
        for k, v in keep.items(): mm2 = mm2.replace(k, v)
        t = t.replace(mm, mm2, 1)
        print(f'[{D}] home_v3: 홈에 요약·목차 틀이 없어 소제목만 맞춤(전화·위치 링크와 진료시간·오시는 길 상자는 넣지 않음)')
    t = t.replace('</head>', CSS + '</head>', 1) if 'id="hv3-css"' not in t else t
    t = t.replace('</head>', MCSS + '</head>', 1) if 'id="hv3-mcss"' not in t else t
    return t.replace('</body>', MARK + '</body>', 1)

MCSS = ('<style id="hv3-mcss">@media(max-width:760px){'
        'main table,article table{display:block;max-width:100%;overflow-x:auto;-webkit-overflow-scrolling:touch}'
        'main th,main td,article th,article td{min-width:6.5em;word-break:keep-all;overflow-wrap:normal}'
        'main th:first-child,main td:first-child,article th:first-child,article td:first-child{min-width:5.5em}'
        'main table caption,article table caption{text-align:left;white-space:normal}'
        '}</style>')

def do_home(p, t):
    if MARK in t: return t
    f = home_facts(t)
    art = re.search(r'<article class="section article home-article".*?</article>', t, re.S)
    if not art: return other_home(t, f)
    a = art.group(0)
    if f:
        # 12-11 22:51 사용자: 전화 상담·위치 보기는 '한 줄 요약' 위, 첫 소개 글(lead2) 상자 안에 같이
        inner = (f'<a class="hv3-tel" href="tel:{f["tel"]}">전화 상담 {f["tel_s"]}</a>'
                 + (f'<a class="hv3-mapl" href="{f["map"]}" target="_blank" rel="noopener">위치 보기</a>' if f['map'] else ''))
        a2, n = re.subn(r'(<p class="lead2"[^>]*>.*?)(</p>)', lambda m: m.group(1) + '<span class="hv3-links">' + inner + '</span>' + m.group(2), a, count=1, flags=re.S)
        if not n: a2, n = re.subn(r'(<section class="tldr"[^>]*>.*?</section>)', lambda m: m.group(1) + '<p class="hv3-links">' + inner + '</p>', a, count=1, flags=re.S)
        if n: a = a2; log['links'] += 1
        box = ('<div class="hv3-info"><div class="hv3-box"><b>진료시간</b><dl>' + re.sub(r'\s+', ' ', f['hours']) + '</dl></div>'
               '<div class="hv3-box"><b>오시는 길</b>' + (f'<p>{html.escape(f["road"])}</p>' if f['road'] else '') + (f'<p>{html.escape(f["near"])}</p>' if f['near'] else '')
               + (f'<a class="hv3-map" href="{f["map"]}" target="_blank" rel="noopener">위치 보기 ↗</a>' if f['map'] else '')
               + f'<a class="hv3-banner" href="tel:{f["tel"]}"><small>전화 상담</small>{f["tel_s"]}</a></div></div>')
        a2, n = re.subn(r'(<nav class="toc"[^>]*>.*?)(</nav>)', lambda m: m.group(1) + box + m.group(2), a, count=1, flags=re.S)
        if n: a = a2; log['boxes'] += 1
    else:
        print(f'[{D}] home_v3: 홈 진료시간·주소·전화 블록을 찾지 못해 링크·상자는 넣지 않음')
    # 소제목: 본문(body2) + 자주 묻는 질문
    a = re.sub(r'(<div class="body2">.*?</div>\s*(?=<section class="faq2"|<section class="refs"|<p class="disclaimer"))', lambda m: rewrite_h2(m.group(1)), a, count=1, flags=re.S)
    a = re.sub(r'(<section class="faq2"[^>]*>\s*<h2[^>]*>.*?</h2>)', lambda m: rewrite_h2(m.group(1)), a, count=1, flags=re.S)
    t = t.replace(art.group(0), a, 1)
    t = t.replace('</head>', CSS + '</head>', 1) if 'id="hv3-css"' not in t else t
    t = t.replace('</head>', MCSS + '</head>', 1) if 'id="hv3-mcss"' not in t else t
    return t.replace('</body>', MARK + '</body>', 1)

def do_card(p, t):
    if MARK in t: return t
    # 번호 소제목(<section id="cN"><h2><span>NN</span>…) 과 자주 묻는 질문 h2
    t2 = t; n = [0]
    def sec(m):
        h = re.match(r'(\s*)(<h2\b[^>]*>)(.*?)</h2>', m.group(2), re.S)
        if not h: return m.group(0)
        new = fmt(h.group(3), n[0])
        if new is None: return m.group(0)
        n[0] += 1; log['h2'] += 1
        return m.group(1) + h.group(1) + h.group(2) + new + '</h2>' + m.group(2)[h.end():]
    t2 = re.sub(r'(<section id="c\d{1,2}"[^>]*>)(\s*<h2\b[^>]*>.*?</h2>)', sec, t2, flags=re.S)
    def faq(m):
        new = fmt(m.group(2), n[0])
        if new is None: return m.group(0)
        n[0] += 1; log['h2'] += 1
        return m.group(1) + new + '</h2>'
    if n[0] == 0:
        cl = clinic_name(t2)
        m = next((x for x in (re.search(r'<article\b.*?</article>', t2, re.S), re.search(r'<main.*?</main>', t2, re.S)) if x and '<h2' in x.group(0)), None)
        if m: t2 = t2.replace(m.group(0), rewrite_main_h2(m.group(0), cl), 1)
    else:
        t2 = re.sub(r'(<h2\b[^>]*>)([^<]*자주 묻는 질문[^<]*)</h2>', faq, t2, count=1)
    t2 = t2.replace('</head>', MCSS + '</head>', 1) if 'id="hv3-mcss"' not in t2 else t2
    return t2.replace('</body>', MARK + '</body>', 1)

home = OUT / 'index.html'
if not home.exists(): print(f'[{D}] home_v3: 홈 없음'); sys.exit(0)
t = home.read_text(encoding='utf-8')
m = re.search(r'"@type":\s*"ItemList".*?\]\s*\}', t, re.S)
urls = re.findall(r'"url":\s*"https?://[^/"]+(/[^"]*)"', m.group(0)) if m else []
cards = []
for u in urls:
    u2 = u.strip('/')
    if not u2: continue
    for q in (OUT / u2 / 'index.html', OUT / (u2 + '.html'), OUT / u2):
        if q.is_file():
            if q not in cards: cards.append(q)
            break
new = do_home(home, t)
if new != t:
    log['pages'] += 1
    if not DRY: home.write_text(new, encoding='utf-8')
for q in cards[:6]:
    c = q.read_text(encoding='utf-8'); nc = do_card(q, c)
    if nc != c:
        log['pages'] += 1
        if not DRY: q.write_text(nc, encoding='utf-8')
print(f'[{D}] home_v3: 쪽 {log["pages"]}(홈+카드 {len(cards[:6])}) · 링크 {log["links"]} · 상자 {log["boxes"]} · 소제목 {log["h2"]}' + (f' · 그대로 둔 소제목 {len(log["h2_skip"])}: {log["h2_skip"][:6]}' if log['h2_skip'] else '') + (' (dry)' if DRY else ''))
