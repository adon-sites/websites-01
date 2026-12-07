#!/usr/bin/env python3
"""tidy.py — 홈·카드 6쪽 정리(사용자 2026-12-08). renew/apply.py 끝에서 불린다. 개별 글(/blog, /articles)은 건드리지 않는다. 홈 카드 이미지도 그대로.
1) 홈: 소제목에 순번(1. 2. …)을 붙이고 어색한 제목을 다듬는다(본문 문장은 그대로). 카드 쪽과 겹치던 안내 그림 2장은 새 그림으로.
2) 카드 6쪽: 끝 구역 제목을 다듬고, 새 글 아래에 남아 있던 개편 전 글(옛 제목·옛 본문·의료진 안내·옛 문의 구역)을 지운다.
3) 겹치던 실사진: 교정·미백 쪽 로비 사진 → 공식 홈페이지 진료실 사진, 임플란트·예방 쪽 상담실 사진 → 사이트에 있던 진료 사진. 캡션은 넣지 않는다."""
import re, json, shutil
from pathlib import Path
HOME = {"고민에 따라 먼저 확인하는 것이 다릅니다": "고민별로 먼저 확인하는 내용", "진료는 이렇게 진행됩니다": "진료 순서 안내",
        "분과별 의료진이 함께 봅니다": "분과별 의료진 협진", "치료 뒤에도 관리가 이어집니다": "치료 후 관리 안내",
        "치아가 다쳤을 때, 이렇게 하세요": "치아가 다쳤을 때 대처 방법", "치아 통증, 이럴 때는 미루지 마세요": "바로 진료가 필요한 치아 통증",
        "진료 과목별로 이런 내용을 안내합니다": "진료 과목별 안내 내용", "건강보험이 적용되는 진료도 있습니다": "건강보험이 적용되는 진료",
        "오실 때 알려 주시면 좋은 것": "내원 전 준비 사항"}
CARD = {"오시기 전에 적어 오시면 좋습니다": "진료 전에 정리해 두면 좋은 것", "발치 전후로 챙기실 것": "발치 전후에 지켜 주셔야 할 것",
        "오시기 전에": "오시기 전에 알려 주시면 좋은 내용", "상담 때 여쭤 보시면 좋습니다": "상담 전에 확인해 두면 좋은 질문"}
GUIDE = {"guide-about-team.jpg": ("guide-home-flow.jpg", "청주치과 청주웰치과 진료 순서 안내 그림"), "guide-about-hours.jpg": ("guide-home-weekend.jpg", "청주치과 청주웰치과 주말·공휴일 진료 안내 그림")}
PHOTO = {"treatments/orthodontics.html": ("lobby.jpg", "official-chairs.jpg", 1200, 600, "청주웰치과 청주치과 진료실 사진"),
         "treatments/whitening.html": ("lobby.jpg", "official-unit.jpg", 1200, 600, "청주웰치과 청주치과 진료 의자 사진"),
         "treatments/implants.html": ("consultation.jpg", "implants.jpg", 1000, 1000, "청주웰치과 청주치과 진료 사진"),
         "treatments/prevention.html": ("consultation.jpg", "prevention.jpg", 1000, 1000, "청주웰치과 청주치과 검진 사진")}
CARDS = ["about.html", "treatments/implants.html", "treatments/orthodontics.html", "treatments/wisdom-teeth.html", "treatments/whitening.html", "treatments/prevention.html"]
SKIP = re.compile(r'자주 묻는|관련 자료|한 줄 요약|진료시간|오시는 길')
def run(out):
    out = Path(out); A = Path(__file__).parent/'tidy_assets'
    for f in A.glob('*.jpg'): shutil.copy(f, out/'images'/f.name)
    p = out/'index.html'; s = p.read_text(encoding='utf-8'); n = 0; log = []
    for i in re.findall(r'<h2 id="(s\d+)">', s):
        m = re.search(r'<h2 id="%s">(.*?)</h2>' % i, s)
        if SKIP.search(m.group(1)): continue
        n += 1; old = m.group(1); base = re.sub(r'^\d+\.\s*', '', old); new = f'{n}. {HOME.get(base, base)}'
        if new == old: continue
        s = s.replace(m.group(0), f'<h2 id="{i}">{new}</h2>', 1)
        s, k = re.subn(r'(<a href="#%s">)%s(</a>)' % (i, re.escape(old)), lambda x: x.group(1) + new + x.group(2), s); log.append(f'{old} → {new} (목차 {k})')
    t = re.search(r'(<nav class="toc"[^>]*>.*?<ol>)(.*?)(</ol>)', s, re.S)
    if t:
        lis = re.findall(r'<li><a href="#(s\d+)">.*?</a></li>', t.group(2)); order = [i for i in re.findall(r'<h2 id="(s\d+)">', s) if i in lis]
        if order != lis:
            mp = {i: re.search(r'<li><a href="#%s">.*?</a></li>' % i, t.group(2)).group(0) for i in lis}; s = s.replace(t.group(0), t.group(1) + ''.join(mp[i] for i in order) + t.group(3), 1)
    ng = 0
    for old, (new, alt) in GUIDE.items():
        m = re.search(r'<figure class="cv2-fig"><img src="/images/%s"[^>]*>(?:<figcaption>[^<]*</figcaption>)?</figure>' % re.escape(old), s)
        if m: s = s.replace(m.group(0), f'<figure class="cv2-fig"><img src="/images/{new}" width="1200" height="675" alt="{alt}" loading="lazy" decoding="async"></figure>', 1); ng += 1
    p.write_text(s, encoding='utf-8')
    nold = nph = 0
    for u in CARDS:
        f = out/u; s = f.read_text(encoding='utf-8')
        for a, b in CARD.items(): s = s.replace(f'<h2>{a}</h2>', f'<h2>{b}</h2>')
        a = s.find('</article>', s.find('<article class="hubp">')); b = s.find('</main>')
        if 0 < a < b and '<nav class="breadcrumb"' in s[a:b]:
            keep = re.search(r'<p data-carousel-home-link="true".*?</p>', s[a:b], re.S)   # 홈으로 가는 키워드 링크 한 줄은 남긴다
            s = s[:a + len('</article>')] + (keep.group(0) if keep else '') + s[b:]; nold += 1
        if u in PHOTO:
            old, new, w, h, alt = PHOTO[u]
            m = re.search(r'<figure class="(cv2-fig photo[^"]*)"><img src="/images/%s"[^>]*>(?:<figcaption>[^<]*</figcaption>)?</figure>' % re.escape(old), s)
            if m: s = s.replace(m.group(0), f'<figure class="{m.group(1)}"><img src="/images/{new}" width="{w}" height="{h}" alt="{alt}" loading="lazy" decoding="async"></figure>', 1); nph += 1
        f.write_text(s, encoding='utf-8')
    print(f'tidy: 홈 소제목 {len(log)}개 순번·제목 · 홈 안내 그림 {ng}장 · 카드 쪽 개편 전 글 삭제 {nold}쪽 · 사진 교체 {nph}곳')
    for l in log: print('   ', l)
