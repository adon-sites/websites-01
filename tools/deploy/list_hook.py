#!/usr/bin/env python3
"""list_hook.py — 병원 사이트의 글 목록 페이지를 색인 대상에서 뺀다 (빌드 출력에만 적용, 멱등).
2026-12-02 사용자 지시("29곳 전체에 지금 실행"). build_site.py 맨 끝 단계에서 부른다 — 생성기가 dist 를 다시 만들어도, 발행으로 쪽 번호 페이지가 새로 생겨도 배포 때마다 적용된다.
usage: list_hook.py <sites/도메인> [--dry]
대상(등록 group 이 hospital·info·wp 인 사이트만 — 마케팅 27곳은 손대지 않는다):
  전체 목록      /blog/ · /blog.html · /journal/ · /articles/ (글 목록 첫 쪽)
  주제별 목록    /blog/topic/… · /blog/category/… · /category/… · /tag/…
  쪽 번호 페이지 …/page/N/ · …/page/N.html
하는 일:
  1) 위 페이지의 <meta name="robots"> 를 noindex,follow 로 바꾼다(없으면 <head> 안에 넣는다).
  2) sitemap*.xml 에서 위 주소의 <url> 항목을 뺀다.
하지 않는 일: 홈, 홈 ItemList 가 가리키는 카드 6장, 개별 글, 그 밖의 쪽, robots.txt, canonical, description 은 그대로 둔다.
             페이지를 지우거나 주소를 바꾸지 않는다. 글 수정일·sitemap lastmod 도 그대로다.
실패해도 배포는 계속한다(build_site.py 가 반환값을 보지 않게 부른다)."""
import html, json, re, sys
from pathlib import Path
from urllib.parse import unquote, urlparse

LIST_RE = [re.compile(x) for x in (
    r'(^|/)page/\d+(/index\.html|\.html)$',                       # 쪽 번호 페이지
    r'^blog(/index\.html|\.html)$',                                # 전체 목록 첫 쪽
    r'^blog/(topic|category|tag)/',                                # 주제별 목록(블로그 아래)
    r'^(category|tag|topic|archive|archives)/',                    # 주제별 목록(최상위)
    r'^(journal|articles|posts|news|column)/index\.html$',         # 전체 목록 첫 쪽(다른 이름)
    r'^(articles|journal|posts)\.html$',
)]
ROBOTS = '<meta name="robots" content="noindex,follow">'
META_RE = re.compile(r'<meta\s+name=["\']robots["\'][^>]*>\s*', re.I)


def norm(u):
    p = unquote(urlparse(u).path) if '://' in u else unquote(u)
    p = re.sub(r'index\.html$', '', p)
    p = re.sub(r'\.html$', '', p)
    return p.rstrip('/') or '/'


def home_cards(home_html):
    """홈 ItemList(카드 6장) 주소 — 목록 무늬에 걸리더라도 절대 손대지 않는다."""
    urls = []
    for m in re.finditer(r'<script\b[^>]*type=["\']application/ld\+json["\'][^>]*>(.*?)</script>', home_html, re.S | re.I):
        try:
            d = json.loads(m.group(1))
        except Exception:
            continue
        nodes = d.get('@graph', [d]) if isinstance(d, dict) else d
        for n in nodes if isinstance(nodes, list) else [nodes]:
            if isinstance(n, dict) and n.get('@type') == 'ItemList':
                for i in n.get('itemListElement', []):
                    it = i.get('item')
                    u = i.get('url') or (it.get('url') if isinstance(it, dict) else it) or ''
                    if u:
                        urls.append(norm(u))
    return set(urls)


def main():
    site = Path(sys.argv[1]).resolve()
    dry = '--dry' in sys.argv
    sj = json.loads((site / 'site.json').read_text(encoding='utf-8'))
    dom = sj['domain']
    if sj.get('group') not in ('hospital', 'info', 'wp'):
        return
    out = site / sj['dist']
    hp = out / 'index.html'
    keep = {'/'} | (home_cards(hp.read_text(encoding='utf-8', errors='replace')) if hp.is_file() else set())
    changed = same = 0
    listed = set()
    for f in sorted(out.rglob('*.html')):
        rel = f.relative_to(out).as_posix()
        if not any(x.search(rel) for x in LIST_RE):
            continue
        u = norm('/' + rel)
        if u in keep:
            continue
        listed.add(u)
        t = f.read_text(encoding='utf-8', errors='replace')
        hm = re.search(r'</head>', t, re.I)
        head, rest = (t[:hm.start()], t[hm.start():]) if hm else (t, '')
        metas = META_RE.findall(head)
        if len(metas) == 1:
            cm = re.search(r'content=["\']([^"\']*)["\']', metas[0], re.I)
            if cm and {v.strip().lower() for v in cm.group(1).split(',') if v.strip()} == {'noindex', 'follow'}:
                same += 1      # 이미 noindex, follow (띄어쓰기만 다른 것 포함) — 그대로 둔다
                continue
        if metas:
            first = [True]

            def rep(m):
                if first[0]:
                    first[0] = False
                    return ROBOTS + ('\n' if m.group(0).endswith('\n') else '')
                return ''
            head2 = META_RE.sub(rep, head)
        else:
            cm = re.search(r'<meta\s+charset[^>]*>\s*', head, re.I) or re.search(r'<head[^>]*>\s*', head, re.I)
            if not cm:
                continue
            head2 = head[:cm.end()] + ROBOTS + '\n' + head[cm.end():]
        if not dry:
            f.write_text(head2 + rest, encoding='utf-8')
        changed += 1
    removed = 0
    smfiles = 0
    for sm in sorted(out.glob('sitemap*.xml')):
        x = sm.read_text(encoding='utf-8', errors='replace')
        n = [0]

        def drop(m):
            loc = re.search(r'<loc>(.*?)</loc>', m.group(0), re.S)
            if loc and norm(html.unescape(loc.group(1)).strip()) in listed:
                n[0] += 1
                return ''
            return m.group(0)
        x2 = re.sub(r'[ \t]*<url>.*?</url>[ \t]*\n?', drop, x, flags=re.S)
        if n[0]:
            removed += n[0]
            smfiles += 1
            if not dry:
                sm.write_text(x2, encoding='utf-8')
    if listed:
        print(f'[{dom}] 글 목록 페이지 색인 제외: 목록 {len(listed)}쪽 · robots 바꿈 {changed} · 이미 noindex,follow {same} · sitemap 에서 뺌 {removed}건({smfiles}개 파일)')


if __name__ == '__main__':
    main()
