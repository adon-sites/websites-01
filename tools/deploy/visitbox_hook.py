#!/usr/bin/env python3
"""visitbox_hook.py — '오시는 길'(그리고 필요하면 '진료시간') 제목이 없던 병원 사이트 오시는 길 쪽에 다른 병원 쪽과 같은 형식의 안내 칸을 넣는다. 빌드 출력에만 적용, 멱등(표식 class="vb-box").
usage: visitbox_hook.py <sites/<도메인> 경로>
  사용자 지시(2026-12-12 03:24): "오시는길 진료시간 다른병원페이지처럼 만들어서 넣어줘" — 365래온·범어로제 2곳·브랜뉴·아트·나의계절 정보·새로운치과.
  값: visit_box.json(각 사이트에 이미 있던 문장에서 옮긴 값). 넣는 자리: before 문자열 바로 앞. 오시는 길 쪽(contact → visit) 한 쪽만 바꾼다."""
import html, json, re, sys
from pathlib import Path
from urllib.parse import quote

E = html.escape
OLD = re.compile(r'<section class="vb-box".*?</section><!--/vb-->', re.S)
CSS = ('<style>.vb-box{box-sizing:border-box;margin:28px 0 34px;display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:22px}'
       '.vb-col{border:1px solid rgba(128,128,128,.22);border-radius:14px;padding:22px 24px;background:rgba(255,255,255,.6)}'
       '.vb-col h2{margin:0 0 14px!important;font-size:1.3rem!important;line-height:1.3!important}'
       '.vb-dl{display:grid;grid-template-columns:92px 1fr;gap:9px 14px;margin:0;font-size:15px;line-height:1.6}'
       '.vb-dl dt{font-weight:700;opacity:.7;margin:0}.vb-dl dd{margin:0;word-break:keep-all}'
       '.vb-map{display:inline-block;margin-top:14px;font-size:14px;font-weight:700;text-decoration:underline}'
       '@media(max-width:560px){.vb-dl{grid-template-columns:78px 1fr;font-size:14px}.vb-col{padding:18px}}</style>')


def dl(rows):
    return '<dl class="vb-dl">' + ''.join(f'<dt>{E(a)}</dt><dd>{E(b)}</dd>' for a, b in rows) + '</dl>'


def box(v):
    cols = []
    if v.get('hours'):
        cols.append(f'<div class="vb-col"><h2>진료시간</h2>{dl(v["hours"])}</div>')
    mp = '' if v.get('nomap') else (f'<a class="vb-map" href="https://map.naver.com/p/search/{quote(v["map"])}" target="_blank" rel="noopener noreferrer">네이버 지도에서 보기 ↗</a>')
    cols.append(f'<div class="vb-col"><h2>오시는 길</h2>{dl(v["way"])}{mp}</div>')
    return f'<section class="vb-box" aria-label="{E(v["name"])} 진료시간과 오시는 길">{CSS}{"".join(cols)}</section><!--/vb-->'


def main():
    site = Path(sys.argv[1]).resolve()
    sj = json.loads((site / 'site.json').read_text(encoding='utf-8')); domain = sj['domain']
    cfg = json.loads((Path(__file__).resolve().parent / 'visit_box.json').read_text(encoding='utf-8'))
    v = cfg.get(domain)
    if not v: return
    out = site / sj.get('dist', 'public')
    p = next((q for q in (out / 'contact' / 'index.html', out / 'contact.html', out / 'visit' / 'index.html', out / 'visit.html') if q.exists()), None)
    if not p: print(f'[{domain}] visitbox: 오시는 길 쪽 없음'); return
    t = p.read_text(encoding='utf-8'); t2 = OLD.sub('', t)
    i = t2.find(v['before'])
    if i < 0: print(f'[{domain}] visitbox: 넣을 자리 없음'); return
    t2 = t2[:i] + box(v) + t2[i:]
    if t2 != t: p.write_text(t2, encoding='utf-8')
    print(f'[{domain}] visitbox: {p.relative_to(out)} 에 안내 칸')


if __name__ == '__main__':
    try: main()
    except Exception as e: print(f'visitbox: 건너뜀 {e!r}')
