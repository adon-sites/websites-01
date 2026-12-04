#!/usr/bin/env python3
"""후처리 빌드 (365raeon.co.kr · beomeorosee.co.kr): 배포 폴더(content/site.json의 dist)의 글·허브·목록 페이지에
① 새론이치과 홈과 통일한 헤더·푸터(chrome) ② 오른쪽 퀵메뉴(quickmenu.html) ③ 추가 정보(tools/extra_info.py)를 반영한다.
홈(index.html)은 tools/build_home.py가 content/home.json으로 생성하며 여기서는 ②③만 적용한다.
글 발행: tools/wp_static_site.py publish <slug> → 그 다음 이 스크립트 실행."""
import json, re, subprocess, sys, pathlib
from html import escape as E
ROOT = pathlib.Path(__file__).resolve().parents[1]
CFG = json.loads((ROOT / 'content' / 'site.json').read_text(encoding='utf-8'))
DIST = ROOT / CFG['dist']
HOME = json.loads((ROOT / 'content' / 'home.json').read_text(encoding='utf-8')) if (ROOT / 'content' / 'home.json').exists() else None
CS, CE = '<!-- chrome:start -->', '<!-- chrome:end -->'
FS, FE = '<!-- chrome-footer:start -->', '<!-- chrome-footer:end -->'


FT2 = '<footer class="sh-footer v2"><div class="sh-wrap"><div class="cols"><div><h2>365래온치과병원</h2><p>경기도 평택시 고덕국제대로 94 우성 고덕타워2 8층<br>대표자 김영준<br>대표전화 <a href="tel:0316622228">031-662-2228</a></p><div class="links"><a href="/about/">병원 소개</a><a href="/blog/">건강정보 전체 글</a><a href="/contact/">진료시간·오시는 길</a><a href="https://m.booking.naver.com/booking/13/bizes/1360454?theme=place&amp;service-target=map-pc&amp;lang=ko&amp;area=bmp&amp;map-search=1" rel="noopener" target="_blank">네이버 예약 ↗</a><a href="https://map.naver.com/p/search/365래온치과병원" rel="noopener" target="_blank">네이버 지도 ↗</a><a href="https://www.365래온치과병원.com/" rel="noopener" target="_blank">공식 홈페이지 ↗</a></div></div><div><h2>진료시간</h2><dl><dt>월·화·수·금</dt><dd>10:00–19:00 (점심 12:30–14:00)</dd><dt>목요일</dt><dd>10:00–21:00 야간진료 (저녁시간 18:00–18:30)</dd><dt>토·일요일</dt><dd>09:00–15:00 (점심 12:00–13:00)</dd><dt>공휴일</dt><dd>진료 여부는 대표전화로 문의</dd><dt>방문 안내</dt><dd>주 7일 진료 · 지하 1~5층 무료 주차</dd></dl></div></div><p class="fine">이 사이트는 365래온치과병원의 진료 안내와 일반적인 치아 건강정보를 제공합니다. 치료 방법, 기간과 결과는 개인의 구강 및 전신 건강 상태에 따라 달라집니다. 정확한 진단과 치료 계획은 치과 진료를 통해 확인해 주세요.</p><p class="fine">© 2026 365래온치과병원 · <a href="/">평택치과</a></p></div></footer>'
def footer_v2(H): return FT2

def chrome_html():
    H = HOME; kw, brand = H['keyword'], H['brand']; logo = H['logo']
    head_css = '<link rel="stylesheet" href="/site-chrome.css?v=1204b">'  # v= 를 바꿔야 브라우저에 남은 옛 CSS(하루 보관)를 쓰지 않는다
    header = (f'{CS}'
              f'<header class="sh-header"><div class="sh-wrap"><a class="sh-brand" href="/" aria-label="{E(kw)} 홈"><img style="width:auto;height:42px" src="/images/logo-h2.png" width="960" height="165" alt="{E(brand)}" decoding="async"><span class="sh-keyword">{E(kw)}</span></a>'
              f'<a class="sh-official" href="/">{E(H.get("right_label", kw))}</a></div></header>{CE}')
    footer = FS + footer_v2(H) + f'<div class="sh-mobile-call"><a href="tel:{H["tel_href"]}">전화 문의</a><a href="{H["map"]}" target="_blank" rel="noopener">네이버 예약</a></div>{FE}'
    return head_css, header, footer


def apply_chrome():
    if not HOME: return 0
    head_css, header, footer = chrome_html()
    theme = HOME.get('theme', {})
    css = (ROOT / 'site-chrome.css').read_text(encoding='utf-8')
    css = ':root{--sh-blue:%s;--sh-navy:%s;--sh-line:%s;--sh-ink:#162e3c}\n' % (theme.get('--blue', '#0074aa'), theme.get('--navy', '#133c54'), theme.get('--line', '#dce5eb')) + css
    (DIST / 'site-chrome.css').write_text(css, encoding='utf-8')
    n = 0
    for p in DIST.rglob('*.html'):
        if p == DIST / 'index.html' or p.name == '404.html': continue
        s = p.read_text(encoding='utf-8', errors='replace'); o = s
        # 기존 템플릿 헤더/퀵바/홈링크/푸터 제거 (최초 1회), 이미 chrome이 있으면 교체
        s = re.sub(re.escape(CS) + r'.*?' + re.escape(CE), '', s, flags=re.S)
        s = re.sub(re.escape(FS) + r'.*?' + re.escape(FE), '', s, flags=re.S)
        s = re.sub(r'<header class="site-header">.*?</header>\s*', '', s, count=1, flags=re.S)
        s = re.sub(r'<nav class="quick"[^>]*>.*?</nav>\s*', '', s, count=1, flags=re.S)
        s = re.sub(r'<div class="wrap">\s*<div class="homelink">.*?</div>\s*</div>\s*', '', s, count=1, flags=re.S)
        s = re.sub(r'<footer>.*?</footer>\s*', '', s, count=1, flags=re.S)
        s = re.sub(r'<link rel="stylesheet" href="/site-chrome\.css(?:\?v=[^"]*)?">', '', s)
        s = s.replace('</head>', head_css + '</head>', 1)
        s = s.replace('<body>', '<body>' + header, 1) if '<body>' in s else s
        s = s.replace('</body>', footer + '</body>', 1)
        if s != o: p.write_text(s, encoding='utf-8'); n += 1
    return n


def apply_quickmenu():
    f = ROOT / 'quickmenu.html'
    if not f.exists(): return 0
    frag = f.read_text(encoding='utf-8'); n = 0
    for p in DIST.rglob('*.html'):
        s = p.read_text(encoding='utf-8', errors='replace')
        s2 = re.sub(r'<!-- quickmenu:start -->.*?<!-- quickmenu:end -->', '', s, flags=re.S)
        if '</body>' in s2: s2 = s2.replace('</body>', frag + '</body>', 1)
        if s2 != s: p.write_text(s2, encoding='utf-8'); n += 1
    return n


if __name__ == '__main__':
    print(json.dumps({'chrome_changed': apply_chrome(), 'quickmenu_changed': apply_quickmenu()}, ensure_ascii=False))
    t = ROOT / 'tools' / 'extra_info.py'
    if t.exists(): subprocess.run([sys.executable, '-I', str(t), 'apply'], check=False)
    # 카드 대상 6쪽 대표 이미지 = 홈 카드 사진 (2026-10-26, 캐러셀 분석)
    subprocess.run([sys.executable, '-I', str(ROOT / 'tools' / 'patch_hubs.py'), str(DIST)], check=False)
