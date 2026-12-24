"""사이트 이름 키워드 띄어쓰기(2026-12-25 사용자 '양천구 치과'처럼 다 띄어쓰기) — home_descriptions.json title_kw 에 적힌 도메인만.
홈은 desc_hook 이 이미 바꾸고, 여기서는 홈 ItemList 카드 쪽의 사이트 이름(og:site_name·application-name·apple-mobile-web-app-title·WebSite 이름) 앞 키워드만 띄어 쓴다. 개별 글 제외. 멱등."""
import json, re, sys
from pathlib import Path
try:
    H = Path(__file__).resolve().parent; site = Path(sys.argv[1]).resolve()
    sj = json.load(open(site / 'site.json', encoding='utf-8')); dom = sj['domain']
    cfg = json.load(open(H / 'home_descriptions.json', encoding='utf-8')); new = (cfg.get('title_kw') or {}).get(dom)
    if not new: sys.exit(0)
    old = new.replace(' ', ''); out = site / (sj.get('dist') or 'public'); hp = out / 'index.html'
    ht = hp.read_text(encoding='utf-8'); urls = []
    for js in re.findall(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', ht, re.S):
        if '"ItemList"' in js: urls += [u.split('/', 3)[3] for u in re.findall(r'"url"\s*:\s*"(https?://[^"/]+/[^"]*)"', js)]
    eo = re.escape(old); n = 0
    sn = (cfg.get('site_names') or {}).get(dom)   # "키워드 | 병원명" 전체 값이 정해진 곳은 병원명 부분까지 그 값으로(2026-12-25 사용자: 신세계안과는 전부 신세계안과의원)
    def val(m_rest): return sn if (sn and m_rest) else new + m_rest
    def fix(t):
        for key in ('og:site_name', 'application-name', 'apple-mobile-web-app-title'):
            t = re.sub(r'((?:property|name)="' + key + r'"\s+content=")(?:' + eo + '|' + re.escape(new) + r')((?: \| |ㅣ)[^"]*)?(?=")', lambda m: m.group(1) + val(m.group(2) or ''), t)
        t = re.sub(r'("@type"\s*:\s*"WebSite"(?:(?!\}).)*?"name"\s*:\s*")(?:' + eo + '|' + re.escape(new) + r')((?: \| |ㅣ)[^"]*)?(?=")', lambda m: m.group(1) + val(m.group(2) or ''), t, flags=re.S)
        return t
    hp.write_text(fix(ht), encoding='utf-8')
    for pg in dict.fromkeys(u for u in urls if u and not u.endswith(('.jpg', '.png', '.webp'))):
        pp = out / pg / 'index.html'
        if not pp.exists(): pp = out / (pg.rstrip('/') + '.html')
        if not pp.exists() or pp == hp: continue
        t = pp.read_text(encoding='utf-8'); t2 = fix(t)
        if t2 != t: pp.write_text(t2, encoding='utf-8'); n += 1
    print(f'sitename_space: {dom} "{new}" 카드 쪽 {n}')
except SystemExit: raise
except Exception as e:
    print(f'sitename_space: 실패 {e}')
