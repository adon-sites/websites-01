#!/usr/bin/env python3
"""tidy.py — 홈·카드 6쪽 정리(사용자 2026-12-08). renew/apply.py 끝에서 불린다. 개별 글(/blog)은 건드리지 않는다.
1) 홈: 목차에 있는 소제목에 순번(1. 2. …)을 붙이고 어색한 제목을 다듬는다(본문 문장은 그대로).
2) 카드 6쪽: 끝 구역 제목을 다듬고, 새 글 아래에 남아 있던 개편 전 글(div.wrap: 옛 제목·옛 본문·옛 옆 칸)을 지운다."""
import re, json
from pathlib import Path
from urllib.parse import urlparse, unquote
HOME = {"고민에 따라 먼저 확인하는 것이 다릅니다": "고민별로 먼저 확인하는 내용", "상담과 검사는 이렇게 진행합니다": "상담과 검사 순서",
        "3인 의료진이 분야를 나누어 진료합니다": "3인 의료진의 분야별 진료", "치료 뒤에도 관리가 이어집니다": "치료 후 관리 안내",
        "칫솔질과 치간 관리, 이렇게 하세요": "칫솔질과 치간 관리 방법", "정기검진, 아프기 전에 받으세요": "정기검진을 받는 시기",
        "원내 공간은 이렇게 나뉘어 있습니다": "원내 공간 안내", "건강보험이 적용되는 진료도 있습니다": "건강보험이 적용되는 진료",
        "오실 때 알려 주시면 좋은 것": "내원 전 준비 사항"}
CARD = {"수술/발치/시술 전후로 챙기실 것": "발치 전후에 지켜 주셔야 할 것", "오시기 전에 적어 오시면 좋습니다": "진료 전에 정리해 두면 좋은 것",
        "오시기 전에": "오시기 전에 알려 주시면 좋은 내용", "상담 때 여쭤 보시면 좋습니다": "상담 전에 확인해 두면 좋은 질문"}
SKIP = re.compile(r'자주 묻는|관련 자료|한 줄 요약|진료시간|오시는 길')
def run(out):
    out = Path(out); p = out/'index.html'; s = p.read_text(encoding='utf-8'); o = s; log = []
    t = re.search(r'<nav class="toc".*?</nav>', s, re.S); assert t, '홈 목차'
    n = 0
    for i in re.findall(r'<h2 id="(s\d+)">', s):          # 화면에 나오는 순서대로
        m = re.search(r'<h2 id="%s">(.*?)</h2>' % i, s)
        if SKIP.search(m.group(1)): continue
        n += 1; old = m.group(1); base = re.sub(r'^\d+\.\s*', '', old); new = f'{n}. {HOME.get(base, base)}'
        if new == old: continue
        s = s.replace(m.group(0), f'<h2 id="{i}">{new}</h2>', 1)
        s, k = re.subn(r'(<a href="#%s">)%s(</a>)' % (i, re.escape(old)), lambda x: x.group(1) + new + x.group(2), s); log.append(f'{old} → {new} (목차 {k})')
    # 목차 순서를 화면 순서와 맞춘다
    t = re.search(r'(<nav class="toc"[^>]*>.*?<ol>)(.*?)(</ol>)', s, re.S); lis = re.findall(r'<li><a href="#(s\d+)">.*?</a></li>', t.group(2)); order = [i for i in re.findall(r'<h2 id="(s\d+)">', s) if i in lis]
    if order != lis:
        mp = {i: re.search(r'<li><a href="#%s">.*?</a></li>' % i, t.group(2)).group(0) for i in lis}; s = s.replace(t.group(0), t.group(1) + ''.join(mp[i] for i in order) + t.group(3), 1)
    if s != o: p.write_text(s, encoding='utf-8')
    cards = []
    for m in re.findall(r'<script type="application/ld\+json"[^>]*>(.*?)</script>', o, re.S):
        try: j = json.loads(m)
        except Exception: continue
        for x in (j.get('@graph', [j]) if isinstance(j, dict) else j):
            if isinstance(x, dict) and x.get('@type') == 'ItemList': cards = [unquote(urlparse(i['url']).path) for i in x['itemListElement']]
    assert len(cards) == 6, cards; nold = 0
    for u in cards:
        f = out/u.strip('/')/'index.html'; s = f.read_text(encoding='utf-8'); o2 = s
        for a, b in CARD.items(): s = s.replace(f'<h2>{a}</h2>', f'<h2>{b}</h2>')
        a = s.find('</article>', s.find('<article class="hubp">')); b = s.find('</main>')
        if 0 < a < b:
            old = s[a + len('</article>'):b]
            if '<div class="wrap">' in old and '<article class="article">' in old: s = s[:a + len('</article>')] + '\n' + s[b:]; nold += 1
        if s != o2: f.write_text(s, encoding='utf-8')
    # 아래쪽 고정 버튼 줄(전화 문의 / 네이버 지도·예약) 제거 — 사용자 2026-12-10. 홈·카드 6쪽은 마크업을 지우고, 글 쪽은 style.css 에서 숨긴다(글 파일은 그대로).
    nb = 0
    for f in [out/'index.html'] + [out/u.strip('/')/'index.html' for u in cards]:
        s = f.read_text(encoding='utf-8'); s2 = re.sub(r'<div class="bottom">.*?</div>', '', s, count=1, flags=re.S)
        if s2 != s: f.write_text(s2, encoding='utf-8'); nb += 1
    print('tidy: 아래 고정 버튼 줄 제거', nb, '쪽')
    print(f'tidy: 홈 소제목 {len(log)}개 순번·제목, 카드 쪽 개편 전 글 삭제 {nold}쪽')
    for l in log: print('   ', l)
