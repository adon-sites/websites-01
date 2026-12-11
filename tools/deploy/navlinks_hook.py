#!/usr/bin/env python3
"""navlinks_hook.py — 병원 사이트 머리 오른쪽 작은 키워드 왼쪽에 '오시는 길 · 진료시간' 링크를 가로로 넣는다. 빌드 출력에만 적용, 멱등(표식 class="nl-sub").
usage: navlinks_hook.py <sites/<도메인> 경로>
  사용자 지시(2026-12-12 02:04): "병원페이지 모든업체 우측 상단 울산 피부과 왼편에 오시는길.진료시간 링크 달아줘 가로로 작은키워드 왼쪽으로 해줘"
  대상: footer_biz.json 의 sites(병원 사이트). 쪽은 bizfoot 과 같다 — 홈 + 홈 카드 쪽(/journal/ 개별 글 제외) + 병원 안내 쪽. 개별 글·글 목록은 건드리지 않는다(규칙 43).
  링크 대상: 안내 쪽(contact → visit → hours 중 있는 것). 그 쪽의 '오시는 길'·'진료시간' 제목에 id(nl-way, nl-hours)를 달아 바로 그 자리로 가게 한다. 제목이 없으면 쪽 맨 위로."""
import json, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bizfoot_hook import card_paths, INFO_DIRS  # noqa: E402

CSS = ('<style id="nl-css">.nl-sub{font-size:13px!important;font-weight:500!important;letter-spacing:0!important;opacity:.78;'
       'margin:0!important;padding:0!important;white-space:nowrap;text-decoration:none!important;color:inherit!important;'
       'background:none!important;border:0!important;box-shadow:none!important;border-radius:0!important;min-height:0!important}'
       '.nl-sub:hover{opacity:1;text-decoration:underline!important}'
       '.nl-dot{display:inline-block!important;font-size:13px!important;opacity:.55;margin:0!important;padding:0 7px!important;line-height:1}'
       '.nl-last{margin-right:16px!important}'
       'nav.nl-has,.nl-wrap,nav.nl-only{display:flex!important;flex-direction:row!important;align-items:center!important;flex-wrap:nowrap!important;gap:0!important}'
       '.nl-has>a,.nl-wrap>a,.nl-only>a{display:inline-block!important;width:auto!important}'
       '.nl-only .nl-last{margin-right:0!important}'
       '@media(max-width:560px){.nl-sub,.nl-dot{font-size:12px!important}.nl-dot{padding:0 5px!important}.nl-last{margin-right:10px!important}}</style>')
OLD = re.compile(r'<a class="nl-sub[^"]*"[^>]*>[^<]*</a>|<span class="nl-dot"[^>]*>[^<]*</span>')


def page_of(out, rel):
    p = out / rel / 'index.html'
    return p if p.exists() else (out / (rel + '.html'))


def mark(t, pat, nid):
    """안내 쪽에서 pat 이 들어간 첫 h2(없으면 h3)에 id 를 단다. 이미 있으면 그대로."""
    if f'id="{nid}"' in t: return t, True
    for tag in ('h2', 'h3'):
        for m in re.finditer(rf'<{tag}(\s[^>]*)?>(.*?)</{tag}>', t, re.S):
            txt = re.sub('<[^>]+>', '', m.group(2))
            if re.search(pat, txt) and '자주 묻는' not in txt:
                attrs = m.group(1) or ''
                if 'id="' in attrs:
                    return t, re.search(r'id="([^"]+)"', attrs).group(1)
                new = f'<{tag} id="{nid}"{attrs}>'
                return t[:m.start()] + new + t[m.start() + len(f'<{tag}{attrs}>'):], True
    return t, False


def main():
    site = Path(sys.argv[1]).resolve()
    sj = json.loads((site / 'site.json').read_text(encoding='utf-8')); domain = sj['domain']
    cfg = json.loads((Path(__file__).resolve().parent / 'footer_biz.json').read_text(encoding='utf-8'))
    if domain not in cfg['sites']: print(f'[{domain}] navlinks: 대상 아님'); return
    out = site / sj.get('dist', 'public'); home = out / 'index.html'
    if not home.exists(): print(f'[{domain}] navlinks: 홈 없음'); return
    info = next((d for d in ('contact', 'visit', 'hours') if page_of(out, d).exists()), None)
    if not info: print(f'[{domain}] navlinks: 안내 쪽 없음'); return
    ip = page_of(out, info); it = ip.read_text(encoding='utf-8')
    href = f'/{info}/' if ip.name == 'index.html' else f'/{info}'
    it2, w = mark(it, r'오시는 ?길|찾아오시는|위치', 'nl-way')
    it2, h = mark(it2, r'진료 ?시간', 'nl-hours')
    if it2 != it: ip.write_text(it2, encoding='utf-8')
    aw = href + (f'#{w}' if isinstance(w, str) else '#nl-way' if w else '')
    ah = href + (f'#{h}' if isinstance(h, str) else '#nl-hours' if h else '')
    # 사용자 02:41 "오시는 길.진료시간 이렇게" → 두 링크를 가운뎃점 하나로 붙여 한 덩어리로
    links = f'<a class="nl-sub" href="{aw}">오시는 길</a><span class="nl-dot" aria-hidden="true">·</span><a class="nl-sub nl-last" href="{ah}">진료시간</a>'
    rels = {''} | {c for c in card_paths(home.read_text(encoding='utf-8')) if not c.startswith('journal/')} | {d for d in INFO_DIRS if page_of(out, d).exists()}
    n = 0
    for rel in sorted(rels):
        p = page_of(out, rel) if rel else home
        if not p.exists(): continue
        t = p.read_text(encoding='utf-8')
        hm = re.search(r'<header\b.*?</header>', t, re.S)
        if not hm: continue
        hd = re.sub(r'<nav class="nl-only"[^>]*></nav>|<span class="nl-wrap"[^>]*>|<!--nlw-->', '', OLD.sub('', hm.group(0)))
        hd = re.sub(r'(<a class="(?:sh-official|header-call|header-home)\b[^>]*>.*?</a>)</span>', r'\1', hd)
        hd2 = None
        navs = [m for m in re.finditer(r'<nav\b([^>]*)>(.*?)</nav>', hd, re.S) if re.search(r'class="[^"]*(nav|homepage-keyword)', m.group(1))]
        one = [m for m in navs if len(re.findall(r'<a\b', m.group(2))) == 1]
        menu = [m for m in navs if len(re.findall(r'<a\b', m.group(2))) > 1]
        km = re.search(r'<a class="(?:sh-official|header-call|header-home)\b[^>]*>.*?</a>', hd, re.S)
        if one:   # 1) 작은 키워드 하나만 있는 nav: 키워드 앞에
            nm = one[0]; attrs = nm.group(1)
            attrs2 = re.sub(r'class="([^"]*)"', lambda c: c.group(0) if 'nl-has' in c.group(1) else f'class="{c.group(1)} nl-has"', attrs, count=1)
            inner = nm.group(2); ai = inner.find('<a')
            hd2 = hd[:nm.start()] + f'<nav{attrs2}>' + inner[:ai] + links + inner[ai:] + '</nav>' + hd[nm.end():]
        elif menu and any('오시는' in m.group(2) for m in menu):   # 3) 메뉴에 오시는 길이 이미 있는 쪽은 그대로
            hd2 = hd
        elif km:  # 2) 오른쪽 키워드가 <a> 하나(sh-official 등): 링크와 함께 묶어 오른쪽에
            hd2 = hd[:km.start()] + '<span class="nl-wrap" style="display:flex;align-items:center;margin-left:auto">' + links + km.group(0) + '</span>' + hd[km.end():]
        else:     # 4) 오른쪽 키워드가 없는 쪽: 오른쪽에 두 링크만
            k = hd.rfind('</div></header>'); k = k if k >= 0 else hd.rfind('</header>')
            hd2 = hd[:k] + '<nav class="nl-only" aria-label="안내" style="display:flex;align-items:center;margin-left:auto">' + links + '</nav>' + hd[k:]
        t2 = t[:hm.start()] + hd2 + t[hm.end():]
        t2 = re.sub(r'<style id="nl-css">.*?</style>', '', t2, flags=re.S).replace('</head>', CSS + '</head>', 1)
        if t2 != t: p.write_text(t2, encoding='utf-8'); n += 1
    print(f'[{domain}] navlinks: 머리 링크 {n}쪽 → {aw} · {ah}')


if __name__ == '__main__':
    try: main()
    except Exception as e: print(f'navlinks: 건너뜀 {e!r}')
