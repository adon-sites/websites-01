#!/usr/bin/env python3
"""faqadd_hook.py — 병원 사이트 홈·홈 카드 쪽의 '자주 묻는 질문'에 키워드 질문을 더한다. 빌드 출력에만 적용, 멱등(같은 질문 글자가 이미 있으면 건너뜀).
usage: faqadd_hook.py <sites/<도메인> 경로> [--list]
  사용자 지시(2026-12-11 11:15): "병원전체페이지에 faq 수정… 해당키워드 관련해서 faq 추가 · 홈과 홈카드만 추가하고 개별글은 건드리지마"
  답: 홈 +6 · 카드 쪽 +3, 키워드 일반 궁금증. 18:25 "전체 다 해서 미리보기보내줘".
  값: faq_add.json {도메인: {"home": [[질문, 답]...], "<카드 경로>": [...]}}. 카드 경로는 홈 ItemList 의 주소 경로 그대로.
  넣는 자리: 그 쪽의 질문 목록(아래 PATS 중 가장 긴 연속 묶음) 마지막 질문 뒤 — 마지막 질문의 마크업을 그대로 본떠 번호만 이어 붙인다.
  FAQPage 구조화 데이터가 있으면 같은 질문을 mainEntity 끝에 더한다. 질문 목록이 없는 쪽은 건너뛰고 로그에 남긴다."""
import html, json, re, sys
from pathlib import Path

PATS = [
    r'<div class="qa-item"><h3><b class="q">Q(?P<n>\d+)\.</b> (?P<q>.*?)</h3><p><b class="a">A(?P<n2>\d+)\.</b> (?P<a>.*?)</p></div>',
    r'<div class="faq-item"><h3><span class="faq-q">Q\.</span> (?P<q>.*?)</h3><p><span class="faq-a">A\.</span> (?P<a>.*?)</p></div>',
    r'<h3>Q(?P<n>\d+)\. (?P<q>.*?)</h3><p>(?P<a>.*?)</p>',
    r'<h3>Q\. (?P<q>.*?)</h3><p>(?P<a>.*?)</p>',
    r'<details><summary>(?P<q>.*?)</summary><p>(?P<a>.*?)</p></details>',
    r'<div class="gd-fq"><strong>(?P<q>.*?)</strong><p>(?P<a>.*?)</p></div>',
]
E = lambda s: html.escape(s, quote=False)


def runs(t):
    best = None
    for pat in PATS:
        ms = list(re.finditer(pat, t, re.S))
        cur = []
        for m in ms:
            if cur and t[cur[-1].end():m.start()].strip() == '':
                cur.append(m)
            else:
                if cur and (best is None or len(cur) > len(best[1])): best = (pat, cur)
                cur = [m]
        if cur and (best is None or len(cur) > len(best[1])): best = (pat, cur)
    return best


def add_items(t, items):
    r = runs(t)
    if not r or len(r[1]) < 2: return t, -1, []
    pat, ms = r; last = ms[-1]; sep = t[ms[-2].end():last.start()] if len(ms) > 1 else ''
    n_last = int(last.group('n')) if 'n' in last.groupdict() and last.group('n') else None
    tpl = last.group(0); off = last.start(); out = []; k = 0; added = []
    for q, a in items:
        if E(q) in t or q in t: continue
        k += 1; s = tpl; added.append((q, a))
        spans = sorted([(last.span(g)[0] - off, last.span(g)[1] - off, g) for g in last.groupdict() if last.group(g) is not None], reverse=True)
        for st, en, g in spans:
            val = {'q': E(q), 'a': E(a)}.get(g, str(n_last + k) if n_last is not None else '')
            s = s[:st] + val + s[en:]
        out.append(s)
    if not out: return t, 0, []
    ins = ''.join(sep + s for s in out)
    return t[:last.end()] + ins + t[last.end():], len(out), added


def add_ld(t, items):
    def fix(m):
        raw = m.group(2)
        try: d = json.loads(raw)
        except Exception: return m.group(0)
        nodes = d.get('@graph', [d]) if isinstance(d, dict) else (d if isinstance(d, list) else [])
        hit = False
        for nd in nodes:
            if isinstance(nd, dict) and nd.get('@type') == 'FAQPage':
                have = {x.get('name') for x in nd.get('mainEntity', [])}
                for q, a in items:
                    if q not in have:
                        nd.setdefault('mainEntity', []).append({'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}}); hit = True
        return m.group(1) + json.dumps(d, ensure_ascii=False) + m.group(3) if hit else m.group(0)
    return re.sub(r'(<script[^>]*application/ld\+json[^>]*>)(.*?)(</script>)', fix, t, flags=re.S)


def card_paths(home):
    out = []
    for m in re.finditer(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', home, re.S):
        try: d = json.loads(m.group(1))
        except Exception: continue
        for nd in (d.get('@graph', [d]) if isinstance(d, dict) else d):
            if isinstance(nd, dict) and nd.get('@type') == 'ItemList':
                for it in nd.get('itemListElement', []):
                    x = it.get('item') if isinstance(it.get('item'), dict) else it
                    u = (x.get('url') if isinstance(x, dict) else '') or it.get('url') or (it.get('item') if isinstance(it.get('item'), str) else '')
                    if u:
                        from urllib.parse import urlparse, unquote
                        out.append(unquote(urlparse(u).path))
    return out


def page_file(out, path):
    p = path.strip('/')
    for c in ((out / p / 'index.html') if p else (out / 'index.html'), out / (p + '.html')):
        if c.exists(): return c
    return None


def main():
    site = Path(sys.argv[1]).resolve(); listing = '--list' in sys.argv
    sj = json.loads((site / 'site.json').read_text(encoding='utf-8')); dom = sj['domain']
    out = site / (sj.get('dist') or 'public')
    if not (out / 'index.html').exists():
        for sub in ('public', 'docs', 'dist'):
            if (site / sub / 'index.html').exists(): out = site / sub; break
    home = (out / 'index.html').read_text(encoding='utf-8')
    pages = [('home', '/')] + [(c, c) for c in card_paths(home)]
    if listing:
        for key, path in pages:
            f = page_file(out, path); t = f.read_text(encoding='utf-8') if f else ''
            r = runs(t) if t else None
            qs = [html.unescape(re.sub('<[^>]+>', '', m.group('q'))) for m in r[1]] if r and len(r[1]) >= 2 else []
            print(json.dumps({'key': key, 'file': str(f.relative_to(out)) if f else None, 'n': len(qs), 'qs': qs}, ensure_ascii=False))
        return
    cfg = json.loads((Path(__file__).resolve().parent / 'faq_add.json').read_text(encoding='utf-8')).get(dom)
    if not cfg: print(f'[{dom}] faqadd: 대상 아님'); return
    rep = []
    for key, path in pages:
        items = cfg.get(key)
        if not items: continue
        f = page_file(out, path)
        if not f: rep.append(f'{key}:쪽없음'); continue
        t = f.read_text(encoding='utf-8'); t2, n, added = add_items(t, items)
        if n < 0: rep.append(f'{key}:질문목록없음'); continue
        t2 = add_ld(t2, added)   # 화면에 실제로 더한 질문만 구조화 데이터에
        if t2 != t: f.write_text(t2, encoding='utf-8')
        rep.append(f'{key}:+{n}')
    print(f'[{dom}] faqadd: ' + ' · '.join(rep))


if __name__ == '__main__':
    try: main()
    except Exception as e: print(f'faqadd: 건너뜀 {e!r}')
