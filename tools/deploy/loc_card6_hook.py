"""홈 6번 카드(오시는 길) → 위치 약도 카드 + 제목 '병원명, 위치 문구' (2026-12-12 사용자). loc_card6.json 에 적힌 도메인만.
홈 index.html 과 6번 카드 쪽만 고친다. 멱등. 실패해도 배포는 계속."""
import json, re, shutil, sys
from pathlib import Path
try:
    H = Path(__file__).resolve().parent; site = Path(sys.argv[1]).resolve()
    cfg = json.load(open(H / 'loc_card6.json', encoding='utf-8'))['sites']
    dom = site.name
    if dom not in cfg or __import__('os').environ.get('LOC_CARD6_SKIP'): sys.exit(0)
    c = cfg[dom]; sj = json.load(open(site / 'site.json', encoding='utf-8')); out = site / (sj.get('dist') or 'public')
    NEW = 'cardloc-6-860.jpg'; OLD = c['old']; n1, n2 = c['title']
    (out / 'images').mkdir(exist_ok=True); shutil.copy(H / 'loc_card6' / f'{dom}.jpg', out / 'images' / NEW)
    def fix(t):
        t = t.replace(OLD, NEW)
        t = re.sub(r'(<img[^>]*?/images/' + re.escape(NEW) + r'"[^>]*?)width="\d+"([^>]*?)height="\d+"', r'\1width="860"\2height="860"', t)
        t = re.sub(r'(<img[^>]*?)width="\d+"([^>]*?)height="\d+"([^>]*?/images/' + re.escape(NEW) + r'")', r'\1width="860"\2height="860"\3', t)
        t = re.sub(r'(/images/' + re.escape(NEW) + r'"(?:(?!\}).)*?"width"\s*:\s*)\d+', r'\g<1>860', t)
        t = re.sub(r'(/images/' + re.escape(NEW) + r'"(?:(?!\}).)*?"height"\s*:\s*)\d+', r'\g<1>860', t)
        if 'og:image" content="' in t and NEW in t.split('og:image" content="', 1)[1][:200]:
            t = re.sub(r'(<meta property="og:image:(?:width|height)" content=")\d+', r'\g<1>860', t)
        return t
    def card(m):
        a = m.group(0)
        return re.sub(r'(<h([34])[^>]*>).*?(</h\2>)', lambda x: x.group(1) + (f'{n1},<br>{n2}' if x.group(2) == '3' else f'{n1}, {n2}') + x.group(3), a, count=1, flags=re.S)
    def titles(t):
        # 화면 카드 제목: 새 그림을 담은 <a> 안 첫 제목 칸(홈 h3, 카드 쪽 아래 목록 h4)
        return re.sub(r'<a [^>]*>(?:(?!</a>).)*?/images/' + re.escape(NEW) + r'(?:(?!</a>).)*?</a>', card, t, flags=re.S)
    def home(t):
        t = titles(fix(t))
        if c.get('anchor'):
            # 카드 그림을 <picture>(webp srcset)로 넣는 사이트(김해치과): 홈 카드 6번 <a> 안 그림·제목 교체
            def a6(m):
                a = m.group(0)
                if 'card-image' not in a: return a
                img = f'<img src="/images/{NEW}" width="860" height="860" alt="{c.get("alt", "")}" loading="lazy" decoding="async">'
                a = re.sub(r'<picture>.*?</picture>', img, a, count=1, flags=re.S)
                return re.sub(r'(<h([23])[^>]*>).*?(</h\2>)', lambda x: x.group(1) + f'{n1},<br>{n2}' + x.group(3), a, count=1, flags=re.S)
            t = re.sub(r'<a href="' + re.escape(c['anchor']) + r'">(?:(?!</a>).)*?</a>', a6, t, flags=re.S)
        # ItemList 6번 이름
        t = re.sub(r'("position"\s*:\s*6\s*,\s*"name"\s*:\s*")[^"]*(")', lambda x: x.group(1) + f'{n1}, {n2}' + x.group(2), t)
        return t
    hp = out / 'index.html'; ht = hp.read_text(encoding='utf-8')
    urls = []
    for js in re.findall(r'<script type="application/ld\+json">(.*?)</script>', ht, re.S):
        if '"ItemList"' in js:
            urls += [u.split('/', 3)[3] if u.count('/') >= 3 else '' for u in re.findall(r'"url"\s*:\s*"(https?://[^"]+)"', js)]
    hp.write_text(home(ht), encoding='utf-8')
    pages = {c['page']} | {u for u in urls if u}
    for pg in sorted(pages):
        pp = out / pg / 'index.html'
        if not pp.exists(): pp = out / (pg.rstrip('/') + '.html')
        if not pp.exists() or pp == hp: continue
        pp.write_text(titles(fix(pp.read_text(encoding='utf-8'))), encoding='utf-8')
    print(f'loc_card6: {dom} ok')
except SystemExit: raise
except Exception as e:
    print(f'loc_card6: 실패 {e}')
