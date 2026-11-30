#!/usr/bin/env python3
"""notice_hook.py — site_notice.json 에 적힌 사이트에만, 빌드 출력의 모든 HTML 쪽에
  ① 바닥글 바로 위: 안내 상자(예: 치과 "본 페이지는 일반적인 치과 정보 안내이며 …")
  ② 바닥글 맨 아래: 무단 복제 금지 문구 + 해시태그 한 줄
을 넣는다. 사용자 지시(2026-11-30 23:07): "청주치과 포함 모든 치과는 이 내용 넣자"(참고: 광화문선치과 바닥).
  대상 쪽(2026-12-01 00:37 사용자 "전체가 아니라 각 업체마다 홈이랑 홈카드 6장만"): 홈 + 홈 ItemList 6개 주소의 쪽만. 글·목록 등 나머지는 건드리지 않는다.
usage: notice_hook.py <sites/<도메인> 경로>   멱등(표식 id="site-notice"). 글 본문·주소·목록은 건드리지 않는다."""
import json, re, sys
from urllib.parse import urlparse, unquote
from pathlib import Path
from html import escape as E

MARK = 'id="site-notice"'
CSS = ('<style id="site-notice-css">.site-notice{box-sizing:border-box;max-width:1120px;margin:40px auto 32px;padding:20px 26px;background:#f6f4ee;'
       'border-radius:10px;color:#555;font-size:14.5px;line-height:1.85;word-break:keep-all}'
       '.site-notice-foot{box-sizing:border-box;max-width:1120px;margin:18px auto 0;padding:16px 20px 6px;border-top:1px solid rgba(128,128,128,.28);'
       'text-align:center;font-size:13.5px;line-height:1.8;word-break:keep-all;opacity:.85}.site-notice-foot p{margin:4px 0}'
       '@media(max-width:1160px){.site-notice{margin:32px 20px 24px}}</style>')


def main():
    site = Path(sys.argv[1]).resolve()
    sj = json.loads((site / 'site.json').read_text(encoding='utf-8')); domain = sj['domain']
    cfg = json.loads((Path(__file__).resolve().parent / 'site_notice.json').read_text(encoding='utf-8')).get('sites', {}).get(domain)
    if not cfg: print(f'[{domain}] notice: 대상 아님'); return
    box = f'<aside class="site-notice" {MARK} aria-label="안내">{E(cfg["notice"])}</aside>' if cfg.get('notice') else ''
    foot = ('<div class="site-notice-foot">' + (f'<p>{E(cfg["copyright"])}</p>' if cfg.get('copyright') else '')
            + (f'<p>{" ".join("#" + E(t.lstrip("#")) for t in cfg.get("tags", []))}</p>' if cfg.get('tags') else '') + '</div>')
    out = site / sj.get('dist', 'public'); n = skip = 0
    home = out / 'index.html'
    if not home.exists(): print(f'[{domain}] notice: 홈 없음'); return
    files = [home]
    for m in re.finditer(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', home.read_text(encoding='utf-8'), re.S):
        try: data = json.loads(m.group(1))
        except Exception: continue
        for nd in (data.get('@graph', [data]) if isinstance(data, dict) else data):
            if isinstance(nd, dict) and nd.get('@type') == 'ItemList':
                for it in nd.get('itemListElement', []):
                    x = it.get('item') if isinstance(it.get('item'), dict) else it
                    u = x.get('url') or it.get('url') or (it.get('item') if isinstance(it.get('item'), str) else '')
                    pth = unquote(urlparse(u or '').path).strip('/')
                    if not pth: continue
                    for c in (out / pth / 'index.html', out / (pth + '.html'), out / pth):
                        if c.is_file(): files.append(c); break
    for f in dict.fromkeys(files):
        s = f.read_text(encoding='utf-8', errors='ignore')
        if MARK in s or 'site-notice-foot' in s: skip += 1; continue
        a = s.find('<footer'); b = s.rfind('</footer>')
        if a < 0 or b < 0 or '</head>' not in s: continue
        s = s[:b] + foot + s[b:]
        s = s[:a] + box + s[a:]
        s = s.replace('</head>', CSS + '</head>', 1)
        f.write_text(s, encoding='utf-8'); n += 1
    print(f'[{domain}] notice: 안내 상자·바닥 문구 {n}쪽' + (f' (이미 있음 {skip})' if skip else ''))


if __name__ == '__main__':
    main()
