#!/usr/bin/env python3
"""mhead_hook.py — 병원 사이트 휴대폰 화면(폭 760px 이하)에서 머리 왼쪽 '로고 + 대표 키워드'를 한 줄로 작게 놓는다. PC 화면은 그대로. 빌드 출력에만 적용, 멱등(표식 id="mh-css").
usage: mhead_hook.py <sites/<도메인> 경로>
  사용자 지시(2026-12-13 01:55): 광주안과 휴대폰 머리 시안 A(한 줄) "a한줄로 해주고 병원페이지 전체 이렇게 다 수정해줘"
  대상: footer_biz.json 의 sites(병원 사이트). 쪽은 navlinks 와 같다 — 홈 + 홈 카드 쪽(/journal/ 개별 글 제외) + 병원 안내 쪽(규칙 43).
  키워드가 길어 오른쪽 '오시는 길 · 진료시간'과 겹칠 자리면 오른쪽 묶음이 다음 줄 오른쪽으로 내려간다."""
import json, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bizfoot_hook import card_paths, INFO_DIRS  # noqa: E402

CSS = ('<style id="mh-css">@media(max-width:760px){'
       '.site-header .brand{flex:0 1 auto!important;flex-direction:row!important;align-items:center!important;flex-wrap:nowrap!important;gap:8px!important;padding:8px 0!important;min-width:0!important}'
       '.site-header .brand img{height:24px!important;width:auto!important;max-width:46vw!important;flex:none}'
       '.site-header .brand>span{font-size:1.02rem!important;line-height:1.15!important;white-space:nowrap!important;letter-spacing:-.02em!important}'
       '.site-header .wrap{flex-wrap:wrap!important;row-gap:0!important}.site-header .wrap>nav{margin-left:auto!important}}</style>')


def page_of(out, rel):
    p = out / rel / 'index.html'
    return p if p.exists() else (out / (rel + '.html'))


def main():
    site = Path(sys.argv[1]).resolve()
    sj = json.loads((site / 'site.json').read_text(encoding='utf-8')); domain = sj['domain']
    cfg = json.loads((Path(__file__).resolve().parent / 'footer_biz.json').read_text(encoding='utf-8'))
    if domain not in cfg['sites']: print(f'[{domain}] mhead: 대상 아님'); return
    out = site / sj.get('dist', 'public'); home = out / 'index.html'
    if not home.exists(): print(f'[{domain}] mhead: 홈 없음'); return
    rels = {''} | {c for c in card_paths(home.read_text(encoding='utf-8')) if not c.startswith('journal/')} | {d for d in INFO_DIRS if page_of(out, d).exists()}
    n = 0
    for rel in sorted(rels):
        p = page_of(out, rel) if rel else home
        if not p.exists(): continue
        t = p.read_text(encoding='utf-8')
        if '<header' not in t: continue
        t2 = re.sub(r'<style id="mh-css">.*?</style>', '', t, flags=re.S).replace('</head>', CSS + '</head>', 1)
        if t2 != t: p.write_text(t2, encoding='utf-8'); n += 1
    print(f'[{domain}] mhead: 휴대폰 머리 한 줄 {n}쪽')


if __name__ == '__main__':
    try: main()
    except Exception as e: print(f'mhead: 건너뜀 {e!r}')
