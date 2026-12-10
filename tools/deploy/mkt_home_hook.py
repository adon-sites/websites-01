#!/usr/bin/env python3
"""mkt_home_hook.py — 애드온 마케팅 사이트 홈 기준 적용(mkt_home.json 에 등록된 도메인만). 빌드 출력에만 적용, 멱등.
usage: mkt_home_hook.py <sites/<도메인> 경로>
  - 홈: title·og:title = '<키워드> | <구절> | 애드온', description·og:description, H1 = '<키워드>, <구절>'
  - 사이트 이름: 모든 페이지 og:site_name = 키워드만, 홈 WebSite name = 키워드만(alternateName 삭제, 병원 사이트 desc_hook 과 같게), WebPage name·description
  - 카드 6장: 카드 제목(h3) = alt = ItemList name. cards[i] 가 null 이면 지금 카드 제목 그대로.
    카드 페이지 6쪽의 대표 이미지 alt(og:image:alt·caption·img alt)도 같은 문구로 맞춘다.
  - title_hook 뒤, cards_hook 앞에서 실행한다(title_hook 이 글 제목 문자열을 전 파일에서 치환하므로 그 뒤에 카드 제목을 확정).
  - 글 제목·본문·주소·이미지 파일은 바꾸지 않는다.
"""
import html, json, re, sys
from pathlib import Path

E = lambda x: html.escape(x, quote=True)


def set_meta(s, attr, key, value):
    tag = f'<meta {attr}="{key}" content="{E(value)}">'
    pat = r'<meta\b(?=[^>]*\b' + attr + r'=["\']' + re.escape(key) + r'["\'])[^>]*>'
    if re.search(pat, s, re.I): return re.sub(pat, lambda _: tag, s, flags=re.I)
    return s.replace('</head>', tag + '</head>', 1)


BODY_CSS = ('<style id="mkt-home-body-style">.home-editorial .home-four-title{margin:28px 0 10px;font-size:19px;font-weight:700}'
            '.home-editorial .home-four{margin:0 0 22px;padding-left:1.3em;font-size:17px;line-height:1.9}'
            '.home-editorial .home-strengths{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}'
            '.home-editorial .home-strengths li{padding:14px 16px;border:1px solid var(--line,#ddd);border-radius:10px;background:var(--pale,#f4f7f9);font-size:15.5px;line-height:1.6;font-weight:600}'
            '.home-editorial .home-steps{width:100%;border-collapse:collapse;margin:18px 0;font-size:16px}'
            '.home-editorial .home-steps th,.home-editorial .home-steps td{border:1px solid var(--line,#ddd);padding:12px 14px;text-align:left;vertical-align:top;line-height:1.7}'
            '.home-editorial .home-steps th{width:5.5em;background:var(--pale,#f4f7f9);white-space:nowrap}'
            '.home-editorial .home-contact a{display:inline-block;margin:6px 10px 6px 0;font-weight:700}'
            '.home-editorial .home-sum{margin:22px 0;padding:18px 22px;border-left:4px solid var(--accent,#0066cc);background:var(--pale,#f4f7f9);border-radius:8px}.home-editorial .home-sum strong{display:block;font-size:15px;margin-bottom:6px}.home-editorial .home-sum p{margin:0;font-size:17px;line-height:1.75;font-weight:600}'
            '.home-editorial .home-toc{margin:0 0 26px;padding:18px 22px;border:1px solid var(--line,#ddd);border-radius:10px}.home-editorial .home-toc strong{display:block;font-size:15px;margin-bottom:8px}.home-editorial .home-toc ol{margin:0;padding-left:1.3em;font-size:16px;line-height:1.9}.home-editorial .home-toc a{color:inherit;text-decoration:none}.home-editorial .home-toc a:hover{text-decoration:underline}'
            '.home-editorial .home-fig{margin:30px auto;max-width:860px}.home-editorial .home-fig img{display:block;width:100%;height:auto;border-radius:12px;border:1px solid var(--line,#ddd)}'
            '.home-editorial .home-faq2 .home-qa{padding:16px 0;border-bottom:1px solid var(--line,#ddd)}.home-editorial .home-faq2 .home-qa h3{margin:0 0 6px;font-size:17.5px;line-height:1.6}.home-editorial .home-faq2 .home-qa p{margin:0;line-height:1.8}'
            '@media(max-width:700px){.home-editorial .home-strengths{grid-template-columns:1fr}}</style>')


def render_body(s, B, kw, C, G):
    """홈 본문(article.home-editorial)을 새 구조로: H1 → 도입 → 처음에 확인하는 네 가지 → 강점 → 섹션 → 상담(단계 표) → FAQ → 상담 안내(회사 정보)."""
    P = lambda ps: ''.join('<p>' + E(p) + '</p>' for p in ps)
    contact = ('<p class="home-contact"><a href="mailto:' + E(C['email']) + '">이메일 ' + E(C['email']) + '</a>'
               '<a href="' + E(C['openChat']) + '" target="_blank" rel="noopener">카카오 오픈채팅 상담</a></p>')
    b = ('<article class="home-editorial" id="keyword-guide"><header class="home-editorial-intro"><h1>' + E(B['h1']) + '</h1><p>' + E(B['intro']) + '</p>'
         '<h3 class="home-four-title">처음에 확인하는 네 가지</h3><ol class="home-four">' + ''.join('<li>' + E(x) + '</li>' for x in B['first_four']) + '</ol>'
         '<ul class="home-strengths">' + ''.join('<li>' + E(x) + '</li>' for x in B['strengths']) + '</ul></header>')
    v2 = B.get('fmt') == 2   # 2026-12-10 병원 사이트와 같은 글 형식: 한 줄 요약 → 이 글의 순서 → 번호 소제목 → Q1./A1.
    if v2:
        heads = [x['heading'] for x in B['sections']] + [B['consult']['heading']]
        b = ('<article class="home-editorial" id="keyword-guide"><header class="home-editorial-intro"><h1>' + E(B['h1']) + '</h1><p>' + E(B['intro']) + '</p>'
             '<div class="home-sum"><strong>한 줄 요약</strong><p>' + E(B['summary']) + '</p></div>'
             '<nav class="home-toc" aria-label="이 글의 순서"><strong>이 글의 순서</strong><ol>' + ''.join(f'<li><a href="#s{i}">' + E(h) + '</a></li>' for i, h in enumerate(heads, 1)) +
             '<li><a href="#homepage-faq">자주 묻는 질문</a></li></ol></nav>'
             '<h3 class="home-four-title">' + E(B.get('four_title', '상담 전에 확인하는 네 가지')) + '</h3><ol class="home-four">' + ''.join('<li>' + E(x) + '</li>' for x in B['first_four']) + '</ol>'
             '<ul class="home-strengths">' + ''.join('<li>' + E(x) + '</li>' for x in B['strengths']) + '</ul></header>')
        figs = {f['after']: f for f in B.get('figs', [])}
        for i, sec in enumerate(B['sections'], 1):
            b += f'<section class="home-practical"><h2 id="s{i}">{i}. ' + E(sec['heading']) + '</h2>' + P(sec['paragraphs']) + '</section>'
            f = figs.get(i)   # 안내 그림(2026-12-10): body json 의 figs = [{"after": 구역 번호, "src", "alt", "w", "h"}] 를 그 구역 바로 아래에 넣는다
            if f: b += f'<figure class="home-fig"><img src="{E(f["src"])}" width="{f["w"]}" height="{f["h"]}" alt="{E(f["alt"])}" loading="lazy" decoding="async"></figure>'
    else:
        for sec in B['sections']: b += '<section class="home-practical"><h2>' + E(sec['heading']) + '</h2>' + P(sec['paragraphs']) + '</section>'
    c = B['consult']
    n_c = len(B['sections']) + 1
    b += ('<section class="home-practical" id="consult-steps"><h2' + (f' id="s{n_c}">{n_c}. ' if v2 else '>') + E(c['heading']) + '</h2>' + P(c['paragraphs']) + '<table class="home-steps"><tbody>' +
          ''.join('<tr><th scope="row">' + E(a) + '</th><td>' + E(t) + '</td></tr>' for a, t in c['steps']) + '</tbody></table>' + contact + '</section>')
    if v2:
        b += ('<section class="home-faq home-faq2" id="homepage-faq"><h2>' + E(kw) + ' 자주 묻는 질문</h2>' +
              ''.join(f'<div class="home-qa"><h3>Q{i}. ' + E(q['question']) + f'</h3><p>A{i}. ' + E(q['answer']) + '</p></div>' for i, q in enumerate(B['faq'], 1)) + '</section>')
    else:
        b += ('<section class="home-faq" id="homepage-faq"><h2>' + E(kw) + ' : 자주 묻는 질문</h2>' +
              ''.join('<details><summary>' + E(q['question']) + '</summary><p>' + E(q['answer']) + '</p></details>' for q in B['faq']) + '</section>')
    rows = [('상호', C['name'] + ' (AD-ON)'), ('대표', C['representative']), ('사업자등록번호', C['businessNumber']), ('소재지', C['address']), ('연락 방법', '이메일 ' + C['email'] + ' · 카카오 오픈채팅')]
    b += ('<section class="home-company" id="company-information"><h2>' + E(B.get('company_heading', '상담 안내')) + '</h2>' + contact + '<dl>' +
          ''.join('<div><dt>' + E(k) + '</dt><dd>' + E(v) + '</dd></div>' for k, v in rows) + '</dl><p class="home-notice">' + E(G['notice']) + '</p></section></article>')
    m = re.search(r'<article class="home-editorial".*?</article>', s, re.S); assert m, '홈 본문(article.home-editorial) 없음'
    s = s[:m.start()] + b + s[m.end():]
    if v2:   # 본문 아래 상담 상자의 말투(~세요 → ~합니다)
        def _cons(mm):
            x = mm.group(0)
            for pa, re_ in ((r'정리해\s*보세요\.', '정리해 드립니다.'), (r'알려\s*주세요\.', '알려 주시면 됩니다.'), (r'문의해\s*주세요\.', '문의하시면 됩니다.'), (r'보내\s*주세요\.', '보내 주시면 됩니다.'), (r'확인해\s*보세요\.', '확인하실 수 있습니다.')): x = re.sub(pa, re_, x)
            return x
        s = re.sub(r'<section class="consultation".*?</section>', _cons, s, flags=re.S)
    faq = {'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [{'@type': 'Question', 'name': q['question'], 'acceptedAnswer': {'@type': 'Answer', 'text': q['answer']}} for q in B['faq']]}
    s, n = re.subn(r'<script type="application/ld\+json" id="homepage-faq-schema">.*?</script>',
                   lambda _: '<script type="application/ld+json" id="homepage-faq-schema">' + json.dumps(faq, ensure_ascii=False).replace('<', '\\u003c') + '</script>', s, flags=re.S)
    assert n == 1, 'FAQPage 없음'
    s = re.sub(r'<style id="mkt-home-body-style">.*?</style>', '', s, flags=re.S).replace('</head>', BODY_CSS + '</head>', 1)
    return s


def main():
    site = Path(sys.argv[1]).resolve()
    sj = json.loads((site / 'site.json').read_text(encoding='utf-8')); domain = sj['domain']
    cfg = json.loads((Path(__file__).resolve().parent / 'mkt_home.json').read_text(encoding='utf-8'))['sites'].get(domain)
    if not cfg or sj.get('group') != 'marketing': print(f'[{domain}] mkt_home: 대상 아님'); return
    out = site / sj['dist']; hf = out / 'index.html'
    kw, phrase, desc = cfg['keyword'], cfg['phrase'], cfg['description']
    title = f'{kw} | {phrase} | 애드온'; h1 = f'{kw}, {phrase}'
    s = hf.read_text(encoding='utf-8')
    s = re.sub(r'<title>.*?</title>', lambda _: '<title>' + E(title) + '</title>', s, count=1, flags=re.S)
    for a, k, v in (('name', 'description', desc), ('property', 'og:title', title), ('property', 'og:description', desc)): s = set_meta(s, a, k, v)
    bf = Path(__file__).resolve().parent / 'mkt_home_body' / f'{domain}.json'
    if bf.exists():
        s = render_body(s, json.loads(bf.read_text(encoding='utf-8')), kw, json.loads((site / 'content/company.json').read_text(encoding='utf-8')),
                        json.loads((site / 'content/homepage-editorial.json').read_text(encoding='utf-8')))
        h1 = json.loads(bf.read_text(encoding='utf-8'))['h1']
    else:
        s, n = re.subn(r'(<h1\b[^>]*>).*?</h1>', lambda m: m[1] + E(h1) + '</h1>', s, count=1, flags=re.S)
        assert n == 1, 'H1 없음'
    # 카드 6장
    grid = re.search(r'<section class="feature-grid[^"]*".*?</section>', s, re.S); assert grid, '카드 영역 없음'
    cards = list(re.finditer(r'<a class="feature" href="([^"]+)">(.*?)</a>', grid[0], re.S)); assert len(cards) == 6, f'카드 {len(cards)}장'
    names = []; pages = []; g = grid[0]
    for i, m in reversed(list(enumerate(cards))):
        block = m[0]
        cur = html.unescape(re.search(r'<h3>(.*?)</h3>', block, re.S)[1])
        new = cfg['cards'][i] or cur
        old_alt = re.search(r'<img\b[^>]*\balt="([^"]*)"', block)[1]
        block = re.sub(r'(<h3>).*?(</h3>)', lambda x: x[1] + E(new) + x[2], block, count=1, flags=re.S)
        block = re.sub(r'(<img\b[^>]*\balt=")[^"]*', lambda x: x[1] + E(new), block, count=1)
        g = g[:m.start()] + block + g[m.end():]
        names.insert(0, new); pages.insert(0, (m[1], old_alt, new))
    s = s[:grid.start()] + g + s[grid.end():]
    def ld(m):
        try: obj = json.loads(m[2])
        except Exception: return m[0]
        t = obj.get('@type') if isinstance(obj, dict) else None
        if t == 'ItemList':
            for it, nm in zip(obj['itemListElement'], names): it['name'] = nm
        elif t == 'WebSite': obj['name'] = kw; obj.pop('alternateName', None)
        elif t == 'WebPage':
            obj['name'] = title; obj['description'] = desc
            for k in ('image', 'primaryImageOfPage'):
                if isinstance(obj.get(k), dict) and 'caption' in obj[k]: obj[k]['caption'] = names[0]
        else: return m[0]
        return m[1] + json.dumps(obj, ensure_ascii=False).replace('<', '\\u003c') + '</script>'
    s = re.sub(r'(<script type="application/ld\+json"[^>]*>)(.*?)</script>', ld, s, flags=re.S)
    s = set_meta(s, 'property', 'og:image:alt', names[0])
    hf.write_text(s, encoding='utf-8')
    if bf.exists() and (site / 'scripts/optimize_home_fonts.py').exists():  # 홈에 쓰인 글자만 담은 글꼴을 새 본문에 맞춰 다시 만든다(실패하면 기존 글꼴 유지)
        import subprocess
        subprocess.run([sys.executable, 'scripts/optimize_home_fonts.py'], cwd=site)
    # 카드 페이지: 대표 이미지 alt 를 카드 제목과 같게
    fixed = 0
    for href, old_alt, new in pages:
        p = out / href.strip('/') / 'index.html'
        if not p.is_file() or old_alt == E(new): continue
        t = p.read_text(encoding='utf-8'); u = t
        raw = html.unescape(old_alt)
        for o, nn in ((old_alt, E(new)), (json.dumps(raw, ensure_ascii=False)[1:-1], json.dumps(new, ensure_ascii=False)[1:-1])):
            if o: u = u.replace(o, nn)
        if u != t: p.write_text(u, encoding='utf-8'); fixed += 1
    # 사이트 이름: 전 페이지 og:site_name = 키워드만
    sn = 0
    for p in out.rglob('*.html'):
        if p.name == '404.html': continue
        t = p.read_text(encoding='utf-8')
        u = re.sub(r'<meta property="og:site_name" content="[^"]*">', lambda _: f'<meta property="og:site_name" content="{E(kw)}">', t)
        if u != t: p.write_text(u, encoding='utf-8'); sn += 1
    print(f'[{domain}] mkt_home: title {len(title)}자 · description {len(desc)}자 · 카드 제목 6 · 카드 페이지 alt {fixed} · og:site_name {sn}쪽')


if __name__ == '__main__':
    main()
