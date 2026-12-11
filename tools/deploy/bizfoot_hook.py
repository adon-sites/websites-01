#!/usr/bin/env python3
"""bizfoot_hook.py — 병원 사이트 바닥글에 사업자 정보 두 줄(상호·대표·사업자등록번호 / 주소·TEL·FAX)을 넣는다. 빌드 출력에만 적용, 멱등(표식 class="biz-info").
usage: bizfoot_hook.py <sites/<도메인> 경로>
  사용자 지시(2026-12-11 15:20): "모든 병원 페이지 아래 푸터에 상호, 대표자이름, 사업자등록번호, 주소, 전화번호, 팩스 다 넣어줘"(예시: 광주스마일안과의원 바닥글).
  15:21 답: "개별글은 건드리지말고 모두" · 없는 항목은 그 줄에서 뺀다.
  대상 쪽: 홈 + 홈 ItemList(카드) 쪽 + 병원 안내 쪽(about·contact·clinic·location·hours·intro 폴더의 첫 쪽). 개별 글·글 목록·rss·sitemap 은 건드리지 않는다.
  값: footer_biz.json(sites → hospitals). 넣는 자리: <footer> 안 첫 <p class="fine"> 앞, 없으면 </footer> 바로 앞."""
import html, json, re, sys
from pathlib import Path
from urllib.parse import urlparse, unquote

E = html.escape
INFO_DIRS = ('about', 'contact', 'clinic', 'location', 'hours', 'intro', 'visit')
OLD = re.compile(r'<div class="biz-info".*?</div>\s*', re.S)


def block(d):
    l1 = [f'<span class="biz-name">{E(d["name"])}</span>'] + [f'<span>{k} : {E(d[v])}</span>' for k, v in (('대표', 'ceo'), ('사업자등록번호', 'bizno')) if d.get(v)]
    l2 = ([f'<span>{E(d["addr"])}</span>'] if d.get('addr') else []) + [f'<span>{k} {E(d[v])}</span>' for k, v in (('TEL', 'tel'), ('FAX', 'fax')) if d.get(v)]
    st = ('box-sizing:border-box;max-width:1120px;margin:18px auto 0;padding:14px 0 0;border-top:1px solid rgba(128,128,128,.25);'
          'font-size:13px;line-height:1.75;text-align:left;word-break:keep-all;opacity:.85')
    css = '<style>.biz-info p{margin:0}.biz-info span{display:inline-block;margin-right:14px}</style>'
    return f'<div class="biz-info" style="{st}">{css}<p>{"".join(l1)}</p><p>{"".join(l2)}</p></div>'


def card_paths(home_text):
    out = set()
    for m in re.finditer(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', home_text, re.S):
        try: data = json.loads(m.group(1))
        except Exception: continue
        nodes = data.get('@graph', [data]) if isinstance(data, dict) else (data if isinstance(data, list) else [])
        for nd in nodes:
            if isinstance(nd, dict) and nd.get('@type') == 'ItemList':
                for it in nd.get('itemListElement', []):
                    x = it.get('item') if isinstance(it.get('item'), dict) else it
                    u = (x.get('url') if isinstance(x, dict) else '') or it.get('url') or (it.get('item') if isinstance(it.get('item'), str) else '')
                    if u: out.add(unquote(urlparse(u).path).strip('/'))
    return out


def main():
    site = Path(sys.argv[1]).resolve()
    sj = json.loads((site / 'site.json').read_text(encoding='utf-8')); domain = sj['domain']
    cfg = json.loads((Path(__file__).resolve().parent / 'footer_biz.json').read_text(encoding='utf-8'))
    key = cfg['sites'].get(domain)
    if not key: print(f'[{domain}] bizfoot: 대상 아님'); return
    b = block(cfg['hospitals'][key]); out = site / sj.get('dist', 'public')
    home = out / 'index.html'
    if not home.exists(): print(f'[{domain}] bizfoot: 홈 없음'); return
    # 홈 카드가 /journal/ 개별 글을 가리키는 사이트(브랜뉴·아트)는 그 쪽을 건드리지 않는다(규칙 43)
    rels = {''} | {c for c in card_paths(home.read_text(encoding='utf-8')) if not c.startswith('journal/')} | {d for d in INFO_DIRS if (out / d / 'index.html').exists() or (out / (d + '.html')).exists()}
    n = nofoot = 0
    for rel in sorted(rels):
        p = (out / rel / 'index.html') if rel else home
        if not p.exists() and rel: p = out / (rel + '.html')   # 카드 쪽이 <경로>.html 로 나가는 사이트(청주웰)
        if not p.exists(): continue
        t = p.read_text(encoding='utf-8'); t2 = OLD.sub('', t)
        m = re.search(r'<footer\b.*?</footer>', t2, re.S)
        if not m: nofoot += 1; continue
        f = m.group(0); i = f.find('<p class="fine"')
        f2 = (f[:i] + b + f[i:]) if i >= 0 else f[:f.rfind('</footer>')] + b + '</footer>'
        t2 = t2[:m.start()] + f2 + t2[m.end():]
        if t2 != t: p.write_text(t2, encoding='utf-8'); n += 1
    print(f'[{domain}] bizfoot: 바닥글 사업자 정보 {n}쪽 ({key})' + (f' · footer 없음 {nofoot}' if nofoot else ''))


if __name__ == '__main__':
    try: main()
    except Exception as e: print(f'bizfoot: 건너뜀 {e!r}')
