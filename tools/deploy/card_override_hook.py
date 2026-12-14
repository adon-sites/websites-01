"""홈 카드 그림을 병원 제공 그림으로 바꾸기(2026-12-14 사용자 '홈카드 수정하자'). card_override.json 에 적힌 도메인만.
홈과 홈 ItemList 카드 쪽만 고친다(개별 글 제외). 생성기가 만드는 webp·srcset 변형까지 통째로 새 그림 한 장으로 바꾼다. 멱등. 실패해도 배포는 계속.
설정: sites.<도메인>.stems = 카드 1~6 옛 그림 이름 앞부분(예 'cardu-1-860', 'feature-1.'), names = 새 그림 이름(card_override/<도메인>/<이름>)."""
import json, os, re, shutil, sys
from pathlib import Path
try:
    H = Path(__file__).resolve().parent; site = Path(sys.argv[1]).resolve(); dom = site.name
    cfg = json.load(open(H / 'card_override.json', encoding='utf-8'))['sites']
    if dom not in cfg or os.environ.get('CARD_OVERRIDE_SKIP'): sys.exit(0)
    c = cfg[dom]; sj = json.load(open(site / 'site.json', encoding='utf-8')); out = site / (sj.get('dist') or 'public')
    (out / 'images').mkdir(exist_ok=True)
    for n in c['names']: shutil.copy(H / 'card_override' / dom / n, out / 'images' / n)
    pairs = [(s, n) for s, n in zip(c['stems'], c['names']) if s]
    def fix(t):
        for s, n in pairs:
            es = re.escape(s)
            # <picture> 안 <source> 중 옛 그림 → 지움, <img> 통째로 새 그림 한 장
            t = re.sub(r'<source[^>]*/images/(?:[\w.-]+/)*' + es + r'[^>]*>', '', t)
            def img(m):
                tag = m.group(0); alt = re.search(r'\balt="([^"]*)"', tag); cls = re.search(r'\bclass="([^"]*)"', tag)
                ld = re.search(r'\bloading="(\w+)"', tag); fp = 'fetchpriority="high" ' if 'fetchpriority="high"' in tag else ''
                return (f'<img src="/images/{n}" width="860" height="860" alt="{alt.group(1) if alt else ""}"' + (f' class="{cls.group(1)}"' if cls and cls.group(1) else '')
                        + f' loading="{ld.group(1) if ld else "lazy"}" {fp}decoding="async">')
            t = re.sub(r'<img\b[^>]*/images/(?:[\w.-]+/)*' + es + r'[^>]*>', img, t)
            # 나머지(og·JSON-LD 등) 주소
            t = re.sub(r'/images/(?:[\w.-]+/)*' + es + r'[^"\'\s,)<]*', '/images/' + n, t)
            en = re.escape(n)
            t = re.sub(r'(/images/' + en + r'"(?:(?!\}).)*?"width"\s*:\s*)\d+', r'\g<1>860', t)
            t = re.sub(r'(/images/' + en + r'"(?:(?!\}).)*?"height"\s*:\s*)\d+', r'\g<1>860', t)
        m = re.search(r'<meta property="og:image" content="([^"]+)"', t)
        if m and any(n in m.group(1) for _, n in pairs):
            t = re.sub(r'(<meta property="og:image:(?:width|height)" content=")\d+', r'\g<1>860', t)
        return t
    hp = out / 'index.html'; ht = hp.read_text(encoding='utf-8'); urls = []
    for js in re.findall(r'<script type="application/ld\+json"[^>]*>(.*?)</script>', ht, re.S):
        if '"ItemList"' in js:
            urls += [u.split('/', 3)[3] if u.count('/') >= 3 else '' for u in re.findall(r'"url"\s*:\s*"(https?://[^"]+)"', js)]
    hp.write_text(fix(ht), encoding='utf-8'); np_ = 1
    for pg in sorted({u for u in urls if u and '/images/' not in u and not u.endswith(('.jpg', '.png', '.webp'))}):
        pp = out / pg / 'index.html'
        if not pp.exists(): pp = out / (pg.rstrip('/') + '.html')
        if not pp.exists() or pp == hp: continue
        pp.write_text(fix(pp.read_text(encoding='utf-8')), encoding='utf-8'); np_ += 1
    print(f'card_override: {dom} {np_}쪽')
except SystemExit: raise
except Exception as e:
    print(f'card_override: 실패 {e}')
