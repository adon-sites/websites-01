#!/usr/bin/env python3
"""home_lp_hook.py — 병원 사이트 홈을 '글만으로 짠 구역형' 틀로 다시 그린다(빌드 출력에만, 멱등). 설정 tools/deploy/home_lp.json 의 도메인만.
2026-12-31 19:26 사용자: "통이미지 있는 건 다 없애고 홈 메인에서 텍스트로만 가이드(doctorphill-clinic.com)처럼 체계적으로 구성".
  홈   : 카드 6장은 그대로 → [왼쪽 상담·진료시간·오시는 길·목차 상자 | 오른쪽 머리(H1·소개·한 줄 요약·버튼·진료시간 칸) → 번호 구역(문단·번호 카드·단계·표·묶음 카드) → 자주 묻는 질문 → 관련 자료 → 오시는 길(구글 지도)]
         통이미지와 본문 사이 안내 그림은 빼고, 실사진(figure class 에 photo·real·real-photo)은 제자리에 둔다(2027-01-01 12:51 사용자). 문장은 그 사이트에 있던 것을 그대로 쓰고, home_lp.json 의 extra 로 구역을 보충할 수 있다.
  카드 쪽: 통이미지(intro-*)가 있는 쪽에서만 그 그림을 뺀다. 글은 그대로.
build_site.py 맨 끝에서 부른다(다른 후처리가 끝난 홈을 읽는다). usage: home_lp_hook.py <sites/<도메인>> [--dry]"""
import html, json, re, sys
from html.parser import HTMLParser
from pathlib import Path

site = Path(sys.argv[1]).resolve(); DRY = '--dry' in sys.argv
sj = json.loads((site / 'site.json').read_text(encoding='utf-8')); D = sj['domain']
cfg = json.loads((Path(__file__).resolve().parent / 'home_lp.json').read_text(encoding='utf-8'))['sites'].get(D)
if cfg is None: sys.exit(0)
OUT = site / sj['dist']; MARK = '<!--lp-home-->'
home = OUT / 'index.html'
if not home.is_file(): sys.exit(0)
h = home.read_text(encoding='utf-8')

def text(s): return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', s))).strip()
def esc(s): return html.escape(s, quote=False)

VOID = {'img', 'br', 'hr', 'input', 'meta', 'link', 'source', 'col', 'wbr'}
class Top(HTMLParser):
    """html 조각을 맨 위 단계 덩어리 (tag, class, raw) 로 나눈다."""
    def __init__(self, src):
        super().__init__(convert_charrefs=False); self.src = src; self.depth = 0; self.out = []; self.cur = None
        self.ls = [0]
        for m in re.finditer('\n', src): self.ls.append(m.end())
        self.feed(src); self.close()
    def off(self): l, c = self.getpos(); return self.ls[l - 1] + c
    def handle_starttag(self, tag, attrs):
        if self.depth == 0: self.cur = (tag, dict(attrs).get('class') or '', self.off())
        if tag in VOID:
            if self.depth == 0:
                e = self.src.index('>', self.off()) + 1; self.out.append((tag, self.cur[1], self.src[self.cur[2]:e])); self.cur = None
            return
        self.depth += 1
    def handle_startendtag(self, tag, attrs):
        if self.depth == 0:
            s = self.off(); e = self.src.index('>', s) + 1; self.out.append((tag, dict(attrs).get('class') or '', self.src[s:e]))
    def handle_endtag(self, tag):
        if tag in VOID or self.depth == 0: return
        self.depth -= 1
        if self.depth == 0 and self.cur:
            e = self.src.index('>', self.off()) + 1; self.out.append((self.cur[0], self.cur[1], self.src[self.cur[2]:e])); self.cur = None
def blocks(src): return Top(src).out
def inner(raw): return raw[raw.index('>') + 1: raw.rindex('<')]

# 2027-01-01 16:02 사용자 "왼쪽 목차쪽 퀵메뉴가 스크롤하면 아래가 잘린다": 왼쪽 안내를 촘촘하게 줄이고, 그래도 화면보다 길면 그 안에서 스크롤되게 한다.
SIDE_FIT = '''.lp-toc{list-style:decimal outside}.lp-side .lp-toc{padding-left:24px}.lp-toc li{display:list-item}
@media(min-width:981px){.lp-side{top:84px;gap:8px;font-size:.84rem;max-height:calc(100vh - 100px);overflow-y:auto;overscroll-behavior:contain;scrollbar-width:thin}
.lp-side .lp-box{padding:14px 16px 13px}.lp-side .lp-label{margin-bottom:8px;font-size:.66rem}.lp-side .lp-box b.t{font-size:.94rem;margin-bottom:6px}.lp-side .lp-box p{margin-bottom:6px;line-height:1.55}
.lp-side .lp-btn{padding:8px 8px;margin-top:6px}.lp-side .lp-btn.p small{display:none}.lp-side .lp-box dl{gap:3px 10px}.lp-side .lp-toc{line-height:1.45;font-size:.8rem}.lp-side .lp-toc li{margin:2px 0}}
'''
CSS = '''.lp{max-width:1200px;margin:0 auto;padding:44px 20px 10px;display:grid;grid-template-columns:270px minmax(0,1fr);gap:0 34px;align-items:start}
.lp-side{position:sticky;top:96px;display:grid;gap:12px;font-size:.93rem}.lp-box{background:var(--paper,#fff);border:1px solid var(--line,#e5e5e5);padding:22px 22px 20px}
.lp-label{display:flex;align-items:center;gap:10px;margin:0 0 12px;font-size:.72rem;font-weight:800;letter-spacing:.2em;color:var(--brand,#333)}.lp-label:before{content:"";width:22px;height:2px;background:var(--brand,#333);flex:none}
.lp-box b.t{display:block;font-size:1.02rem;color:var(--ink,#222);margin:0 0 8px}.lp-box p{margin:0 0 10px;color:var(--ink-2,#555);line-height:1.7}
.lp-btn{display:block;text-align:center;text-decoration:none;font-weight:800;padding:13px 10px;border:1px solid var(--brand-deep,#222);color:var(--brand-deep,#222);background:var(--paper,#fff);margin-top:8px}
.lp-btn.p{background:var(--brand-deep,#222);color:#fff}.lp-btn.p small{display:block;font-weight:400;font-size:.7rem;letter-spacing:.3em;opacity:.8}.lp-btn.k{background:#fbe300;border-color:#fbe300;color:#3a2f00}
.lp-box dl{display:grid;grid-template-columns:auto 1fr;gap:7px 14px;margin:0}.lp-box dt{font-weight:800;color:var(--brand,#333)}.lp-box dd{margin:0;color:var(--ink,#222)}
.lp-toc{margin:0;padding-left:18px;line-height:1.6}.lp-toc li{margin:5px 0}.lp-toc a{color:var(--ink-2,#555);text-decoration:none}.lp-toc a:hover{color:var(--brand,#333)}
.lp-hero{background:linear-gradient(135deg,var(--tint,#f5f5f5),var(--brand-soft,#eee));padding:52px 38px 34px}
.lp-hero h1{font-size:clamp(1.7rem,3.3vw,2.5rem);line-height:1.38;margin:0 0 18px;color:var(--ink,#222);letter-spacing:-.02em}.lp-hero h1 em{font-style:normal;color:var(--brand-deep,#222);display:block}
.lp-lead{font-size:1.04rem;line-height:1.9;color:var(--ink-2,#555);margin:0 0 14px}
.lp-quote{border-left:4px solid var(--brand,#333);background:var(--paper,#fff);padding:14px 18px;margin:0 0 20px;font-weight:700;color:var(--ink,#222);line-height:1.75}
.lp-cta{display:flex;gap:10px;flex-wrap:wrap;margin:0 0 26px}.lp-cta a{min-width:190px;margin:0}
.lp-stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));border:1px solid var(--line,#e5e5e5);background:var(--paper,#fff)}.lp-stats div{padding:16px 18px;border-right:1px solid var(--line,#e5e5e5)}.lp-stats div:last-child{border-right:0}
.lp-stats small{display:block;font-size:.76rem;font-weight:800;color:var(--brand,#333);margin-bottom:5px}.lp-stats b{font-size:.98rem;color:var(--ink,#222)}
.lp-sec{padding:54px 38px 8px;background:var(--paper,#fff);scroll-margin-top:90px}.lp-sec h2{font-size:clamp(1.3rem,2.4vw,1.75rem);line-height:1.4;margin:0 0 14px;color:var(--ink,#222);letter-spacing:-.01em;border:0;padding:0}
.lp-sec p{line-height:1.9;margin:0 0 14px}.lp-sec h3{font-size:1.06rem;margin:22px 0 8px;color:var(--ink,#222)}
.lp-sec.dark{background:var(--brand-deep,#222);color:#fff;margin:46px 0 0;padding:46px 38px 34px}.lp-sec.dark h2,.lp-sec.dark h3{color:#fff}.lp-sec.dark .lp-label{color:#f3d98b}.lp-sec.dark .lp-label:before{background:#f3d98b}.lp-sec.dark .lp-lead,.lp-sec.dark p{color:#f1ecf2}.lp-sec.dark a{color:#fff}
.lp-nums{list-style:none;margin:18px 0 20px;padding:0;display:grid;grid-template-columns:repeat(auto-fit,minmax(215px,1fr));gap:10px;counter-reset:n}
.lp-nums li{counter-increment:n;border:1px solid var(--line,#e5e5e5);border-top:3px solid var(--brand,#333);background:var(--bg,#fafafa);padding:20px 20px 18px;line-height:1.7}.lp-nums li:before{content:counter(n,decimal-leading-zero);display:block;font-size:.74rem;font-weight:800;letter-spacing:.18em;color:var(--brand,#333);margin-bottom:8px}
.lp-nums b{display:block;font-size:1.02rem;margin-bottom:4px}
.lp-steps{list-style:none;margin:18px 0 20px;padding:0;counter-reset:s}.lp-steps li{counter-increment:s;position:relative;padding:16px 0 16px 62px;border-bottom:1px solid var(--line,#e5e5e5);line-height:1.75}.lp-steps li:first-child{border-top:1px solid var(--line,#e5e5e5)}
.lp-steps li:before{content:counter(s,decimal-leading-zero);position:absolute;left:0;top:16px;width:42px;height:42px;display:flex;align-items:center;justify-content:center;background:var(--brand-soft,#eee);color:var(--brand-deep,#222);font-weight:800}
.lp-steps b{display:block;color:var(--ink,#222)}
.lp-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px;margin:18px 0 20px}.lp-card{border:1px solid var(--line,#e5e5e5);padding:22px 22px 12px;background:var(--paper,#fff)}.lp-card h3{margin:0 0 8px}.lp-card p,.lp-card li{color:var(--ink-2,#555)}.lp-card ul{padding-left:18px;margin:0 0 12px}
.lp-sec.dark .lp-card{background:transparent;border-color:rgba(255,255,255,.3)}.lp-sec.dark .lp-card p{color:#f1ecf2}
.lp-note{border-left:4px solid var(--brand,#333);background:var(--tint,#f5f5f5);padding:16px 20px;margin:18px 0 20px;line-height:1.8}.lp-sec.dark .lp-note{background:rgba(255,255,255,.1);border-color:#f3d98b}
.lp-photo{margin:20px 0 22px}.lp-photo img{display:block;width:100%;height:auto}.lp-photo.sm{max-width:560px}
.lp-ul{margin:10px 0 18px;padding-left:20px;line-height:1.8}.lp-ul li{margin:4px 0}
.lp-tbl{overflow-x:auto;margin:18px 0 20px;border:1px solid var(--line,#e5e5e5)}.lp-tbl table{width:100%;border-collapse:collapse;font-size:.95rem;min-width:520px;margin:0}.lp-tbl caption{text-align:left;font-weight:800;padding:12px 16px;color:var(--ink,#222);background:var(--tint,#f5f5f5)}
.lp-tbl thead th{background:var(--brand-deep,#222);color:#fff;text-align:left;padding:12px 16px;border:0}.lp-tbl td,.lp-tbl tbody th{padding:12px 16px;border-top:1px solid var(--line,#e5e5e5);text-align:left;vertical-align:top;line-height:1.7}.lp-tbl tbody th{background:var(--tint,#f5f5f5);color:var(--ink,#222);min-width:112px;max-width:260px}
.lp-faq h3{margin:0;padding:18px 0 6px;border-top:1px solid var(--line,#e5e5e5);font-size:1.04rem}.lp-faq h3:first-of-type{border-top:2px solid var(--ink,#222)}.lp-faq p{color:var(--ink-2,#555);margin:0 0 18px}
.lp-refs ul{list-style:none;margin:12px 0 14px;padding:0;display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:8px}.lp-refs li a{display:block;border:1px solid var(--line,#e5e5e5);padding:12px 16px;text-decoration:none;color:var(--ink,#222);font-weight:700}.lp-refs li a:after{content:" →";color:var(--brand,#333)}
.lp-map iframe{display:block;width:100%;height:380px;border:0;margin:14px 0 12px}.lp-tags{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 6px}.lp-tags span{background:var(--tint,#f5f5f5);padding:4px 12px;font-size:.86rem;color:var(--ink-2,#555)}
.lp-fine{font-size:.86rem;color:var(--ink-2,#555);line-height:1.75;padding:26px 38px 30px;background:var(--paper,#fff);margin:0}
@media(max-width:980px){.lp{grid-template-columns:minmax(0,1fr);padding-top:26px}.lp-side{position:static;order:2;margin-top:26px}.lp-main{order:1}.lp-toc-box{display:none}}
@media(max-width:640px){.lp{padding-left:0;padding-right:0}.lp-side{padding:0 16px}.lp-hero{padding:34px 20px 26px}.lp-sec{padding:40px 20px 6px}.lp-sec.dark{padding:36px 20px 26px;margin-top:34px}.lp-fine{padding:22px 20px}.lp-grid{grid-template-columns:1fr}.lp-cta a{flex:1;min-width:0}.lp-stats{grid-template-columns:1fr 1fr}.lp-stats div{border-bottom:1px solid var(--line,#e5e5e5)}.lp-steps li{padding-left:54px}}'''

def split_title(li):
    """'제목: 설명' 또는 '<strong>제목</strong> 설명' → (제목, 설명 html). 아니면 (None, li)."""
    m = re.match(r'^\s*<(strong|b)>(.*?)</\1>\s*[:·—-]?\s*(.+)$', li, re.S)
    if m and len(text(m.group(2))) <= 26: return text(m.group(2)).rstrip(':'), m.group(3).strip()
    m = re.match(r'^([^<:]{2,22}):\s+(.+)$', li.strip(), re.S)
    if m: return m.group(1).strip(), m.group(2).strip()
    return None, li.strip()

def lis(raw): return [inner(r) for t, c, r in blocks(inner(raw)) if t == 'li']

def is_photo(cls): return bool({'photo', 'real', 'real-photo'} & set(cls.split()))
def photo_html(cls, raw):
    m = re.search(r'<img[^>]+>', raw)
    return f'<figure class="lp-photo{" sm" if "sm" in cls.split() else ""}">{m.group(0)}</figure>' if m else ''

def render_blocks(bl, first_lead=True):
    out = []; lead_done = not first_lead; i = 0
    n_h3 = sum(1 for t, c, r in bl if t == 'h3')
    while i < len(bl):
        t, c, r = bl[i]
        if t == 'figure' and is_photo(c):      # 실사진은 그대로 둔다(사용자 2027-01-01 12:51 "실사진 원래 사용하던 거 그대로 텍스트 중간중간")
            out.append(photo_html(c, r)); log['photos'] = log.get('photos', 0) + 1; i += 1; continue
        if t == 'figure' or (t == 'img') or (t == 'p' and '<img' in r and not text(r)): log['figures'] += 1; i += 1; continue
        if t == 'h3' and n_h3 >= 2:
            cards = []; held = []
            while i < len(bl) and bl[i][0] == 'h3':
                card = [bl[i][2]]; i += 1
                while i < len(bl) and bl[i][0] in ('p', 'ul') and 'ex' not in bl[i][1].split():
                    card.append(re.sub(r'^<ul[^>]*>', '<ul>', bl[i][2]) if bl[i][0] == 'ul' else bl[i][2]); i += 1
                while i < len(bl) and bl[i][0] == 'figure':
                    if is_photo(bl[i][1]): held.append(photo_html(bl[i][1], bl[i][2])); log['photos'] = log.get('photos', 0) + 1
                    else: log['figures'] += 1
                    i += 1
                cards.append('<div class="lp-card">' + ''.join(card) + '</div>')
            out.append('<div class="lp-grid">' + ''.join(cards) + '</div>'); out += held; continue
        if t == 'p':
            cl = c.split()
            if 'ex' in cl or 'note' in cl: out.append(f'<p class="lp-note">{inner(r)}</p>')
            elif not lead_done and text(r): out.append(f'<p class="lp-lead">{inner(r)}</p>'); lead_done = True
            else: out.append(r)
        elif t == 'ul':
            items = lis(r)
            if len(items) >= 3 and max(len(text(x)) for x in items) <= 120 and not any('<a ' in x for x in items):
                o = []
                for x in items:
                    ti, de = split_title(x); o.append(f'<li><b>{esc(ti)}</b>{de}</li>' if ti else f'<li>{de}</li>')
                out.append('<ol class="lp-nums">' + ''.join(o) + '</ol>')
            else: out.append(re.sub(r'^<ul[^>]*>', '<ul class="lp-ul">', r))
        elif t == 'ol':
            o = []
            for x in lis(r):
                ti, de = split_title(x); o.append(f'<li><b>{esc(ti)}</b>{de}</li>' if ti else f'<li>{de}</li>')
            out.append('<ol class="lp-steps">' + ''.join(o) + '</ol>')
        elif t == 'table' or (t == 'div' and '<table' in r):
            m = re.search(r'<table.*?</table>', r, re.S); out.append('<div class="lp-tbl">' + re.sub(r'^<table[^>]*>', '<table>', m.group(0)) + '</div>')
        elif t in ('script', 'style'): pass
        else: out.append(r)
        i += 1
    return '\n'.join(out)

def extra_blocks(spec):
    """home_lp.json extra 구역의 blocks → html. ["p", 글] ["note", 글] ["table", 머리, 줄들, 제목?] ["steps", [[제목, 설명]]] ["nums", [[제목, 설명]]]"""
    o = []
    for b in spec:
        k = b[0]
        if k == 'p': o.append(f'<p>{esc(b[1])}</p>')
        elif k == 'note': o.append(f'<p class="ex">{esc(b[1])}</p>')
        elif k == 'table':
            cap = f'<caption>{esc(b[3])}</caption>' if len(b) > 3 and b[3] else ''
            o.append('<table>' + cap + '<thead><tr>' + ''.join(f'<th scope="col">{esc(x)}</th>' for x in b[1]) + '</tr></thead><tbody>'
                     + ''.join('<tr>' + ''.join((f'<th scope="row">{esc(x)}</th>' if j == 0 else f'<td>{esc(x)}</td>') for j, x in enumerate(r)) + '</tr>' for r in b[2]) + '</tbody></table>')
        elif k == 'steps': o.append('<ol>' + ''.join(f'<li><strong>{esc(t)}</strong> {esc(d)}</li>' for t, d in b[1]) + '</ol>')
        elif k == 'nums': o.append('<ul>' + ''.join(f'<li><strong>{esc(t)}</strong> {esc(d)}</li>' for t, d in b[1]) + '</ul>')
    return '\n'.join(o)

def strip_intro(page):
    """통이미지(intro-*)를 뺀다. 지도·해시태그는 돌려준다."""
    m = re.search(r'<section class="home-intro".*?</section>', page, re.S)
    if not m: return page, '', '', 0
    seg = m.group(0)
    mp = re.search(r'<iframe.*?</iframe>', seg, re.S); tg = re.search(r'<p class="home-tags">(.*?)</p>', seg, re.S)
    n = len(re.findall(r'<img[^>]+/images/intro-', seg))
    return page, (mp.group(0) if mp else ''), (tg.group(1) if tg else ''), n

log = {'figures': 0, 'intro': 0, 'cards_intro': 0, 'sections': 0, 'extra': 0, 'dark': 0}

def build_home(h):
    if MARK in h: return None
    a = re.search(r'<section class="home-intro"', h); art = re.search(r'<article class="section article home-article"[^>]*>', h)
    if not art: return None
    start = a.start() if a and a.start() < art.start() else art.start()
    end = h.index('</article>', art.start()) + len('</article>')
    seg = h[art.start():end]
    _, map_html, tags_html, log['intro'] = strip_intro(h)
    h1 = re.search(r'<h1[^>]*>(.*?)</h1>', seg, re.S).group(1).strip()
    lead = re.search(r'<p class="lead2">(.*?)</p>', seg, re.S); lead = re.sub(r'<span class="hv3-links">.*?</span>', '', lead.group(1), flags=re.S).strip() if lead else ''
    tl = re.search(r'<section class="tldr".*?<p>(.*?)</p>', seg, re.S); tldr = tl.group(1).strip() if tl else ''
    b2 = re.search(r'<div class="body2">(.*)</div>\s*(?=<section class="faq2"|<section class="refs"|<p class="more-line"|<p class="disclaimer"|</div>\s*</article>)', seg, re.S)
    body = b2.group(1) if b2 else ''
    faq = re.search(r'<section class="faq2"[^>]*>(.*?)</section>', seg, re.S); refs = re.search(r'<section class="refs"[^>]*>(.*?)</section>', seg, re.S)
    more = re.search(r'<p class="more-line">.*?</p>', seg, re.S); disc = re.search(r'<p class="disclaimer">(.*?)</p>', seg, re.S)
    log['figures'] = 0
    tel = re.search(r'href="tel:([0-9+\-]+)"[^>]*>(?:(?!</a>).)*?(\d{2,4}-\d{3,4}-\d{4}|1\d{3}-\d{4})', h, re.S)
    telh, teln = (tel.group(1), tel.group(2)) if tel else ('', '')
    if not teln:
        m = re.search(r'href="tel:([0-9+\-]+)"', h); telh = m.group(1) if m else ''; teln = telh
    naver = re.search(r'https://(?:naver\.me|map\.naver\.com|m\.place\.naver\.com|place\.map\.naver\.com)[^"\']+', h); kakao = re.search(r'https://pf\.kakao\.com/[^"\']+', h)
    con = re.search(r'<section class="section tint home-contact".*?</section>', h, re.S); con = con.group(0) if con else ''
    dls = re.findall(r'<dl class="dl">(.*?)</dl>', con, re.S)
    hours = re.findall(r'<dt>(.*?)</dt><dd>(.*?)</dd>', dls[0], re.S) if dls else []
    addr = ''; find = ''
    if len(dls) > 1:
        for dt, dd in re.findall(r'<dt>(.*?)</dt><dd>(.*?)</dd>', dls[1], re.S):
            if text(dt) in ('도로명', '주소'): addr = text(dd)
            if text(dt) in ('찾기', '오시는 길', '위치'): find = text(dd)
    KW = cfg.get('kw') or text(h1).split(' ')[0]; name = cfg.get('name') or sj.get('name') or ''
    # 구역 나누기
    parts = re.split(r'(<h2\b[^>]*>.*?</h2>)', body, flags=re.S); secs = []
    for i in range(1, len(parts), 2):
        hm = re.match(r'<h2\b([^>]*)>(.*?)</h2>', parts[i], re.S); sid = re.search(r'id="([^"]+)"', hm.group(1))
        h2t = hm.group(2).strip()
        if '<' not in h2t: h2t = re.sub(r'^\d{1,2}\s*[.)]\s*', '', h2t)      # 번호는 꼬리표에 있으므로 제목 앞 '1. ' 은 뗀다
        secs.append({'id': sid.group(1) if sid else f'lp{i}', 'h2': h2t, 'html': parts[i + 1]})
    for ex in cfg.get('extra', []):
        s = {'id': ex['id'], 'h2': esc(ex['h2']), 'html': extra_blocks(ex['blocks'])}; log['extra'] += 1
        pos = next((k for k, x in enumerate(secs) if x['id'] == ex.get('after')), len(secs) - 1); secs.insert(pos + 1, s)
    out_secs = []; toc = []; last_dark = -9; darks = 0
    for n, s in enumerate(secs, 1):
        bl = blocks(s['html']); kinds = [t for t, c, r in bl if t not in ('figure',)]
        plain = all(t == 'p' for t in kinds) and 1 <= len(kinds) <= 3 and not any(t == 'figure' and is_photo(c) for t, c, r in bl)
        dark = plain and n > 1 and n - last_dark > 2 and darks < 2
        if dark: last_dark = n; darks += 1
        out_secs.append(f'<section class="lp-sec{" dark" if dark else ""}" id="{s["id"]}">\n<p class="lp-label">{n:02d}</p>\n<h2>{s["h2"]}</h2>\n{render_blocks(bl)}\n</section>')
        toc.append((s['id'], re.sub(r'^\s*\d{1,2}\s*[.)]\s*', '', text(s['h2']).split(' : ', 1)[-1])))
    log['sections'] = len(secs); log['dark'] = darks
    # H1: '키워드 병원명, 문장' 이면 뒤 문장을 강조 줄로
    hm = re.match(r'^(.{2,40}?)[,:]\s+(.+)$', text(h1)); h1_html = f'{esc(hm.group(1))} <em>{esc(hm.group(2))}</em>' if hm and '<' not in h1 else h1
    btn_tel = f'<a class="lp-btn p" href="tel:{telh}">{teln} 상담 문의</a>' if telh else ''
    stats = ''.join(f'<div><small>{text(dt)}</small><b>{text(dd)}</b></div>' for dt, dd in hours[:4])
    hero = (f'<section class="lp-hero">\n<p class="lp-label">{esc(name)}</p>\n<h1>{h1_html}</h1>\n' + (f'<p class="lp-lead">{lead}</p>\n' if lead else '')
            + (f'<p class="lp-quote">{tldr}</p>\n' if tldr else '') + f'<p class="lp-cta">{btn_tel}<a class="lp-btn" href="#lp-way">오시는 길</a></p>\n'
            + (f'<div class="lp-stats" aria-label="진료시간">{stats}</div>\n' if stats else '') + '</section>')
    faq_html = ''
    if faq:
        fh = re.search(r'<h2[^>]*>(.*?)</h2>', faq.group(1), re.S); rest = re.sub(r'<h2[^>]*>.*?</h2>', '', faq.group(1), count=1, flags=re.S)
        faq_html = f'<section class="lp-sec lp-faq" id="faq">\n<p class="lp-label">FAQ</p>\n<h2>{fh.group(1).strip() if fh else "자주 묻는 질문"}</h2>\n{rest}\n</section>'; toc.append(('faq', '자주 묻는 질문'))
    refs_html = ''
    if refs:
        rh = re.search(r'<h2[^>]*>(.*?)</h2>', refs.group(1), re.S); rest = re.sub(r'<h2[^>]*>.*?</h2>', '', refs.group(1), count=1, flags=re.S)
        refs_html = f'<section class="lp-sec lp-refs" id="refs">\n<p class="lp-label">GUIDE</p>\n<h2>{rh.group(1).strip() if rh else "관련 자료"}</h2>\n{rest}\n{more.group(0) if more else ""}\n</section>'; toc.append(('refs', '관련 자료'))
    way = (f'<section class="lp-sec lp-map" id="lp-way">\n<p class="lp-label">LOCATION</p>\n<h2>{esc(KW)} : 오시는 길</h2>\n' + (f'<p class="lp-lead">{esc(addr)}{(" · " + esc(find)) if find else ""}</p>\n' if addr else '')
           + map_html + (f'\n<p class="lp-tags">{tags_html}</p>' if tags_html else '') + '\n</section>') if (map_html or addr) else ''
    side = ['<div class="lp-box"><p class="lp-label">CONTACT</p><b class="t">' + esc(KW) + ' 상담</b>' + (f'<p>{esc(cfg["side"])}</p>' if cfg.get('side') else '')
            + (f'<a class="lp-btn p" href="tel:{telh}">{teln}<small>전화 연결</small></a>' if telh else '') + (f'<a class="lp-btn k" href="{kakao.group(0)}" rel="noopener" target="_blank">카카오톡 채널</a>' if kakao else '') + '</div>']
    if hours: side.append('<div class="lp-box"><p class="lp-label">HOURS</p><dl>' + ''.join(f'<dt>{text(dt)}</dt><dd>{text(dd)}</dd>' for dt, dd in hours) + '</dl></div>')
    if addr or naver: side.append('<div class="lp-box"><p class="lp-label">LOCATION</p>' + (f'<b class="t">{esc(find)}</b>' if find else '') + (f'<p>{esc(addr)}</p>' if addr else '')
                                  + (f'<a class="lp-btn" href="{naver.group(0)}" rel="noopener" target="_blank">네이버 지도 보기</a>' if naver else '') + '</div>')
    side.append('<nav class="lp-box lp-toc-box" aria-label="목차"><p class="lp-label">목차</p><ol class="lp-toc">' + ''.join(f'<li><a href="#{i}">{esc(t)}</a></li>' for i, t in toc) + '</ol></nav>')
    new = (f'{MARK}\n<article class="lp" id="guide">\n<aside class="lp-side">\n' + '\n'.join(side) + '\n</aside>\n<div class="lp-main">\n' + hero + '\n' + '\n'.join(out_secs) + '\n'
           + faq_html + '\n' + refs_html + '\n' + way + '\n' + (f'<p class="lp-fine">{disc.group(1)}</p>\n' if disc else '') + '</div>\n</article>\n')
    h2 = h[:start] + new + h[end:]
    return h2.replace('</head>', f'<style id="lp-home">{CSS}{SIDE_FIT}{cfg.get("css", "")}</style>\n</head>', 1)

FAQ_MAX = int(cfg.get('faq_max', 10))      # 사용자 2026-12-31 20:13 "자주 묻는 질문 10개 정도로 줄이자" — 앞에서부터 10개만 남긴다(구조화 데이터도 같게)
def trim_faq(h):
    n0 = [0]
    def cut_pairs(m):
        pairs = re.findall(r'<h3\b.*?</h3>\s*(?:<p\b.*?</p>\s*)+', m.group(2), re.S); n0[0] = max(n0[0], len(pairs))
        if len(pairs) <= FAQ_MAX: return m.group(0)
        head = m.group(2)[:m.group(2).index(pairs[0])]
        return m.group(1) + head + ''.join(pairs[:FAQ_MAX]) + m.group(3)
    h = re.sub(r'(<section class="lp-sec lp-faq"[^>]*>)(.*?)(</section>)', cut_pairs, h, flags=re.S)
    gd = list(re.finditer(r'<div class="gd-fq">.*?</div>', h, re.S))
    if len(gd) > FAQ_MAX:
        n0[0] = max(n0[0], len(gd))
        for m in reversed(gd[FAQ_MAX:]): h = h[:m.start()] + h[m.end():]
    def ld(m):
        try: j = json.loads(m.group(2))
        except Exception: return m.group(0)
        ch = False
        for node in (j.get('@graph') if isinstance(j, dict) and '@graph' in j else [j]):
            if isinstance(node, dict) and node.get('@type') == 'FAQPage' and len(node.get('mainEntity', [])) > FAQ_MAX:
                node['mainEntity'] = node['mainEntity'][:FAQ_MAX]; ch = True
        return m.group(1) + json.dumps(j, ensure_ascii=False) + '</script>' if ch else m.group(0)
    h = re.sub(r'(<script\b[^>]*application/ld\+json[^>]*>)(.*?)</script>', ld, h, flags=re.S)
    log['faq'] = (n0[0], min(n0[0], FAQ_MAX)) if n0[0] else None
    return h

def strip_only(h):
    """이미 구역형으로 짜인 홈(mode: strip): 통이미지와 본문 그림만 뺀다. 지도·해시태그·글은 그대로."""
    if MARK in h: return None
    h2, a = re.subn(r'<img[^>]+/images/intro-[^>]+>', '', h); m = re.search(r'<main[^>]*>.*</main>', h2, re.S)
    if not m: return None
    seg, b = re.subn(r'<figure class="cv2-fig(?![^"]*\b(?:photo|real)\b)[^"]*">.*?</figure>', '', m.group(0), flags=re.S)      # 안내 그림만 빼고 실사진은 둔다
    log['intro'] = a; log['figures'] = b; log['sections'] = len(re.findall(r'<h2', seg))
    return h2[:m.start()] + MARK + seg + h2[m.end():]

new = strip_only(h) if cfg.get('mode') == 'strip' else build_home(h)
if new is None:
    print(f'[{D}] home_lp: 홈 본문(home-article)을 찾지 못했거나 이미 적용됨 — 그대로 둠');
else:
    new = trim_faq(new)
    if not DRY: home.write_text(new, encoding='utf-8')
# 카드 쪽: 통이미지(intro-*)가 있는 쪽에서만 그 그림을 뺀다
for u in set(re.findall(r'"url":\s*"https?://[^/"]+(/[^"]*)"', re.search(r'"@type":\s*"ItemList".*?\]', h, re.S).group(0))) if re.search(r'"@type":\s*"ItemList"', h) else []:
    p = OUT / u.strip('/') / 'index.html'
    if not p.is_file() or u == '/': continue
    t = p.read_text(encoding='utf-8')
    t2, k = re.subn(r'<(figure|div|p)\b[^>]*>\s*<img[^>]+/images/intro-[^>]+>\s*(?:<figcaption>.*?</figcaption>\s*)?</\1>', '', t, flags=re.S)
    if not k: t2, k = re.subn(r'<img[^>]+/images/intro-[^>]+>', '', t)
    if k:
        log['cards_intro'] += k
        if not DRY: p.write_text(t2, encoding='utf-8')
print(f'[{D}] home_lp: 구역 {log["sections"]}(보충 {log["extra"]}, 짙은 띠 {log["dark"]}) · 홈 통이미지 {log["intro"]}장·안내 그림 {log["figures"]}장 뺌·실사진 {log.get("photos", 0)}장 둠 · 카드 쪽 통이미지 {log["cards_intro"]}장 뺌' + (f' · 질문 {log["faq"][0]} → {log["faq"][1]}개' if log.get('faq') else '') + (' (dry)' if DRY else ''))
