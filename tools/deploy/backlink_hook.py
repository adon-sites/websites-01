#!/usr/bin/env python3
"""backlink_hook.py — 지정한 기존 글에만 "관련 사이트 안내" 목록 끝에 링크 1개를 더한다 (빌드 출력에만 적용, 멱등).
usage: backlink_hook.py <sites/도메인>
설정: tools/deploy/extra_backlinks.json  {"links":[{"keyword","url","posts":{"<도메인>":["<slug>",…]}}]}
  - 목록에 있는 글(dist/blog/<slug>/index.html)의 <section class="hospital-links publication-backlinks link-bundle">("관련 사이트 안내") 안 </ul> 앞에
    <li><a href="url">keyword</a></li> 를 넣는다. 그 목록이 없는 예전 형식 글은 <section class="hospital-links">("병원 홈페이지 안내") 끝에 넣는다.
    이미 그 url 이 있으면 그대로 둔다.
  - 목록에 없는 글·새로 발행되는 글·목록 밖 사이트는 손대지 않는다. 글 수정일(dateModified)은 올리지 않는다.
  - 실패해도 배포는 계속한다(build_site.py 가 반환값을 보지 않는다).
예약 백링크(2026-12-02 사용자 지시 "기존 글에 하루 80편씩 순차적으로"): extra_backlinks.json 의
  "schedules":[{"keyword","url","start":"YYYY-MM-DD","per_day":80,"queue_file":"backlink_queue_….json","enabled":true}]
  - queue_file = {"domains":[…],"posts":{"<도메인>":[오래된 글부터 slug…]}} (고정 목록, 만든 뒤 발행된 새 글은 없음)
  - 한국 날짜 기준 start 부터 하루 per_day 편씩, 사이트를 돌아가며 한 편씩 앞에서부터 늘린다. 오늘까지의 몫에 든 글에 위와 같은 자리에 링크를 넣는다.
  - include_new=true 면 대기 목록에 없는 새 글(발행된 순)도 그 사이트 줄 맨 뒤에 붙는다(2026-12-02 14:56 사용자).
  - enabled=false 면 예약분은 넣지 않는다(빌드 출력에만 적용하므로 다음 배포에서 링크가 빠진다). until(YYYY-MM-DD)이 있으면 그날 몫에서 멈춘다.
"""
import json, os, re, sys, html
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

site = Path(sys.argv[1]).resolve()
sj = json.loads((site / 'site.json').read_text(encoding='utf-8'))
dom = sj['domain']; out = site / sj['dist']
cfgp = Path(__file__).resolve().parent / 'extra_backlinks.json'
if not cfgp.exists(): sys.exit(0)
cfg = json.loads(cfgp.read_text(encoding='utf-8'))
# "관련 사이트 안내" 구역은 두 가지다: 지금 형식(… link-bundle) 과 예전 글의 글별 목록(link-bundle 없음). 둘 다 같은 제목이므로 같은 자리에 넣는다.
SEC = re.compile(r'(<section class="hospital-links publication-backlinks[^"]*"[^>]*>.*?)(</ul>\s*</section>)', re.S)
# 예전 형식 글(관련 사이트 안내 목록이 없는 글): '병원 홈페이지 안내' 목록(class="hospital-links" 단독) 끝에 넣는다
SEC_OLD = re.compile(r'(<section class="hospital-links"[^>]*>.*?)(</ul>\s*</section>)', re.S)
added = kept = missing = nosec = 0


def put(slug, kw, url):
    """글 한 편에 링크를 넣는다. 반환: added | kept | missing | nosec"""
    li = f'<li><a href="{html.escape(url, quote=True)}">{html.escape(kw)}</a></li>'
    p = out / 'blog' / slug / 'index.html'
    if not p.is_file(): return 'missing'
    t = p.read_text(encoding='utf-8')
    m = SEC.search(t) or SEC_OLD.search(t)
    if not m: return 'nosec'
    if f'href="{url}"' in m.group(1) or f'href="{url.rstrip("/")}"' in m.group(1):
        # 이미 들어간 링크: 글자(키워드)가 바뀌었으면 글자만 새 키워드로 고친다(2026-12-09 대구다이어트 → 대구다이어트병원)
        sec = re.sub(r'(<a href="' + re.escape(html.escape(url.rstrip('/'), quote=True)) + r'/?">)[^<]*(</a>)', lambda x: x.group(1) + html.escape(kw) + x.group(2), m.group(1))
        if sec != m.group(1): p.write_text(t[:m.start(1)] + sec + t[m.end(1):], encoding='utf-8')
        return 'kept'
    p.write_text(t[:m.end(1)] + li + t[m.end(1):], encoding='utf-8'); return 'added'


for link in cfg.get('links', []):
    for slug in link.get('posts', {}).get(dom, []):
        r = put(slug, link['keyword'], link['url'])
        added += r == 'added'; kept += r == 'kept'; missing += r == 'missing'; nosec += r == 'nosec'
if added or kept or missing or nosec:
    print(f'[{dom}] 추가 백링크: 넣음 {added} · 이미 있음 {kept} · 글 없음 {missing} · 목록 없음 {nosec}')

# 예약 백링크: 기존 글 대기 목록에서 하루 per_day 편씩(사이트를 돌아가며 한 편씩) 앞에서부터 늘린다
for sch in cfg.get('schedules', []):
    if not sch.get('enabled', True): continue
    qp = Path(__file__).resolve().parent / sch['queue_file']
    if not qp.is_file(): print(f'[{dom}] 예약 백링크: 대기 목록 파일 없음 {sch["queue_file"]}'); continue
    q = json.loads(qp.read_text(encoding='utf-8'))
    doms = q['domains']
    if dom not in doms: continue
    today = date.fromisoformat(os.environ['BACKLINK_TODAY']) if os.environ.get('BACKLINK_TODAY') else datetime.now(timezone(timedelta(hours=9))).date()
    if sch.get('until') and today > date.fromisoformat(sch['until']): today = date.fromisoformat(sch['until'])
    n = max(0, (today - date.fromisoformat(sch['start'])).days + 1) * int(sch['per_day'])
    n += int(sch.get('base', 0))   # base: 멈췄다가 다시 시작할 때, 멈추기 전까지 이미 넣은 편수(start 를 다시 시작한 날로 옮기고 그 위에 쌓는다, 2026-12-31)
    if sch.get('include_new'):   # 2026-12-02 14:56 사용자 "새글까지도 포함": 대기 목록을 만든 뒤 발행된 글도 이 사이트 줄 맨 뒤(발행순)에 붙인다
        mylist = list(q['posts'].get(dom, []))
        have = set(mylist) | {s for l in cfg.get('links', []) for s in l.get('posts', {}).get(dom, [])}
        extra = []
        for md in (site / 'content' / 'posts').glob('*.md'):
            if md.stem in have: continue
            m = re.search(r'^date:\s*(\S+)', md.read_text(encoding='utf-8')[:800], re.M)
            extra.append((m.group(1).strip('"\'') if m else '9999', md.stem))
        new_slugs = [s for _, s in sorted(extra)]
        # new_now(2026-12-03 01:51 사용자 "매 글 하단 묶음에도 넣어"): 새 글은 차례를 기다리지 않고 발행 때 바로 넣는다(하루 per_day 는 기존 글에만 쓴다)
        q['posts'][dom] = mylist if sch.get('new_now') else mylist + new_slugs
    L = [len(q['posts'].get(d, [])) for d in doms]; me = doms.index(dom); mine = 0; left = n; r = 0; top = max(L) if L else 0
    while left > 0 and r < top:
        for j in range(len(doms)):
            if L[j] > r:
                if left <= 0: break
                left -= 1; mine += j == me
        r += 1
    c = {'added': 0, 'kept': 0, 'missing': 0, 'nosec': 0}
    for slug in q['posts'].get(dom, [])[:mine]:
        c[put(slug, sch['keyword'], sch['url'])] += 1
    if sch.get('include_new') and sch.get('new_now'):
        cn = {'added': 0, 'kept': 0, 'missing': 0, 'nosec': 0}
        for slug in new_slugs: cn[put(slug, sch['keyword'], sch['url'])] += 1
        print(f'[{dom}] 예약 백링크({sch["keyword"]}) 새 글 바로 넣기 {len(new_slugs)}편: 넣음 {cn["added"]} · 이미 있음 {cn["kept"]} · 글 없음 {cn["missing"]} · 목록 없음 {cn["nosec"]}')
    print(f'[{dom}] 예약 백링크({sch["keyword"]}, 하루 {sch["per_day"]}편, {today} 까지 전체 {min(n, sum(L))}편 중 이 사이트 {mine}편): 넣음 {c["added"]} · 이미 있음 {c["kept"]} · 글 없음 {c["missing"]} · 목록 없음 {c["nosec"]}')

# 새 글 제외(2026-12-19 16:51 사용자 "광주안과, 양천구치과, 해운대피부과는 마케팅 새 글 발행할 때 백링크 안 들어가게 멈춰줘"):
# extra_backlinks.json 의 exclude_new[{url, from}] — 글의 date 가 from 이후인 글에서만 그 주소의 링크 줄을 뺀다. 그 전에 나간 글의 링크는 그대로 둔다.
ex_new = cfg.get('exclude_new') or []
if ex_new and (site / 'content' / 'posts').is_dir():
    cut = {}
    for md in (site / 'content' / 'posts').glob('*.md'):
        m = re.search(r'^date:\s*["\']?([0-9T:+\-]+)', md.read_text(encoding='utf-8')[:800], re.M)
        if m: cut[md.stem] = m.group(1)
    removed = pages = 0
    for slug, d in cut.items():
        urls = [e['url'] for e in ex_new if d >= e['from'] and not (e.get('to') and d >= e['to'])]   # to: 그 시각 뒤 글에는 다시 넣는다(2026-12-31)
        if not urls: continue
        p = out / 'blog' / slug / 'index.html'
        if not p.is_file(): continue
        t = p.read_text(encoding='utf-8'); n0 = removed
        for u in urls:
            t, k = re.subn(r'<li><a href="' + re.escape(html.escape(u.rstrip('/'), quote=True)) + r'/?"[^>]*>[^<]*</a></li>', '', t); removed += k
        if removed > n0: p.write_text(t, encoding='utf-8'); pages += 1
    print(f'[{dom}] 새 글 제외: {pages}편에서 링크 {removed}개 뺌 (대상 {", ".join(e["url"] for e in ex_new)})')

# 하루 정해진 개수만(2027-01-02 18:16 사용자 "병원페이지 하루 백링크 60~80개 사이 랜덤으로 들어가게끔 설정해줘. 매일 들어가야해", 목록 밖 병원은 "하루 10~20건"):
# extra_backlinks.json 의 daily_quota {from, start_day, sites[27], slots, groups[{min,max,urls}]}.
#  - from 이후에 발행된 글에만 적용한다. 그 전 글의 링크는 건드리지 않는다.
#  - 날짜 D·주소 U 마다 N = min + h(U,D) % (max-min+1) 개. N 을 마케팅 27곳에 나눈다(몫은 모두에게, 나머지는 h 순서로 앞선 곳에 1개씩).
#  - 이 사이트 몫 q 는 그날 이 사이트 글의 발행 순번(0~slots-1) 가운데 h 로 고른 q 자리의 글에 둔다. 나머지 글에서는 그 링크 줄을 뺀다.
#  - 그날 글이 덜 나가 고른 자리가 비면, 날짜가 지난 뒤(다음 빌드) 그날 나간 다른 글로 옮겨 채운다 → 글이 q 편 이상 나간 날은 개수가 맞는다.
#  - start_day 전 날짜(from 은 지났지만 아직 시작 전)는 0개 — 2027-01-02 는 이미 72개가 들어가 있어 더 넣지 않는다.
# 빌드 때마다 같은 결과가 나온다(날짜·주소·사이트·순번의 해시만 쓴다).
dq = cfg.get('daily_quota') or {}
if dq.get('groups') and dom in (dq.get('sites') or []) and (site / 'content' / 'posts').is_dir():
    import hashlib
    def _h(*a): return int(hashlib.sha1('|'.join(map(str, a)).encode()).hexdigest()[:12], 16)
    def dq_quota(u, day, lo, hi, sites, me):
        n = lo + _h('n', u, day) % (hi - lo + 1)
        base, rem = divmod(n, len(sites))
        order = sorted(sites, key=lambda s: _h('s', u, day, s))
        return base + (1 if me in order[:rem] else 0)
    def dq_pick(u, day, me, q, slots, n_posts, done):
        """이 사이트에서 링크를 둘 글의 순번 집합. done=True(지난 날짜)면 빈 자리를 그날 나간 글로 옮긴다."""
        want = sorted(range(slots), key=lambda k: _h('k', u, day, me, k))[:q]
        got = set(k for k in want if k < n_posts)
        if done and n_posts:
            for k in sorted(k for k in want if k >= n_posts):
                j = k % n_posts
                for _ in range(n_posts):
                    if j not in got: got.add(j); break
                    j = (j + 1) % n_posts
        return got
    kst_today = datetime.now(timezone(timedelta(hours=9))).strftime('%Y-%m-%d')
    days = {}
    for md in (site / 'content' / 'posts').glob('*.md'):
        m = re.search(r'^date:\s*["\']?([0-9T:+\-]+)', md.read_text(encoding='utf-8')[:800], re.M)
        if m: days.setdefault(m.group(1)[:10], []).append((m.group(1), md.stem))
    slots = int(dq.get('slots', 30)); removed = pages = kept = 0
    for day, posts in days.items():
        if day < dq['from'][:10]: continue
        posts.sort(); n_posts = len(posts); done = day < kst_today
        keep = {}   # 주소 → 순번 집합
        for g in dq['groups']:
            for u in g['urls']:
                q = 0 if day < dq.get('start_day', dq['from'][:10]) else dq_quota(u, day, g['min'], g['max'], dq['sites'], dom)
                keep[u] = dq_pick(u, day, dom, q, slots, n_posts, done)
        for k, (d, slug) in enumerate(posts):
            if d < dq['from']: continue
            p = out / 'blog' / slug / 'index.html'
            if not p.is_file(): continue
            t = p.read_text(encoding='utf-8'); n0 = removed
            for u, ks in keep.items():
                pat = r'<li><a href="' + re.escape(html.escape(u.rstrip('/'), quote=True)) + r'/?"[^>]*>[^<]*</a></li>'
                if k in ks:      # 남기는 글: 같은 주소가 두 줄이면 한 줄만 둔다(하루 개수가 두 배로 세어지지 않게)
                    kept += 1; hits = list(re.finditer(pat, t))
                    for m in reversed(hits[1:]): t = t[:m.start()] + t[m.end():]; removed += 1
                    continue
                t, c = re.subn(pat, '', t); removed += c
            if removed > n0: p.write_text(t, encoding='utf-8'); pages += 1
    print(f'[{dom}] 하루 정해진 개수: {dq["from"]} 뒤 글 {pages}편에서 링크 {removed}개 뺌 · 남긴 자리 {kept}개')
