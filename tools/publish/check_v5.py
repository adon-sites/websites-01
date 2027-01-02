#!/usr/bin/env python3
"""check_v5.py — 새 글 구조(v5) 마크다운 1편의 발행 전 구조 검사. (배포 때 layout_v5.py 가 같은 규칙으로 변환한다)
usage: python3 -I tools/publish/check_v5.py <sites/<도메인> 경로> <slug> [--keyword 대표키워드]
FAIL 이 하나라도 있으면 exit 1 — 고쳐서 다시 돌린다. 중복·금지어 검사는 sources-01 의 check_md.py 가 따로 한다.
기준: layout: v5 · intro 120~320자 · `## ` 질문형 소제목 5개(각 2문단 이상) · 표 2개(2~4칸, 내용 3~6줄, 서로 다른 절)
      · `## 자주 묻는 질문` 아래 `### ` 질문 6개(답 1문단 이상) · tags 9개 · 소제목 5개 절의 문단 합계 1,000자 이상(전체 분량 1,500~2,500자는 check_md.py 가 본다)
      · `[표] 제목` 줄 바로 다음 줄이 표(`|`)여야 한다(빈 줄 금지)
      · date 는 지금보다 과거(KST) · 본문에 링크·HTML·이미지 없음 · 대표 키워드가 intro 와 tags 에 있음"""
import sys, re, json, datetime, importlib.util
from pathlib import Path

def load_v5():
    p = Path(__file__).resolve().parent.parent / 'deploy' / 'layout_v5.py'
    spec = importlib.util.spec_from_file_location('layout_v5', p); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m

def nchars(t): return len(re.sub(r'\s+', '', t))

# ── 글 품질 검사(2027-01-02 사용자 "마케팅 새 글 발행할때 컨텐츠 퀄리티좀 더 올리자": AI 티 줄이기 · 구체적인 사례·숫자 · 주제 겹침 줄이기) ──
BAN = ['결론적으로', '정리하자면', '요약하자면', '알아보겠습니다', '살펴보겠습니다', '게임 체인저', '패러다임', '시너지', '한 단계 도약',
       '무엇보다 중요한', '도움이 되길', '경우에 따라 다를 수', '에 있어서', '뿐만 아니라', '의 시대', '단순히']
CONCRETE = re.compile(r'\d|["“”‘’\']|예를 들어|가령|라고 적|라고 쓰|라고 묻|라고 말|해 봅시다|떠올려')
STOP = set('어떻게 무엇 무엇을 무엇부터 하나요 나요 할까요 있나요 되나요 이유 방법 기준 순서 확인 점검 안내 정보 경우 때 어떤 어디 왜 먼저 해야 써야 봐야'.split())
def _core(t): return {w for w in re.findall(r'[가-힣A-Za-z]{2,}', t) if w not in STOP}
def _ending(sent):
    t = re.sub(r'[.?!"”’\')\]]+$', '', sent.strip())
    return t[-3:]
def quality(site, slug, meta, doc, F, W):
    # 보이지 않는 문자(폭 없는 공백·방향 표시·특수 공백 등): 글에 섞여 있으면 지우고 다시 쓴다(2027-01-02 19:09 사용자 지시)
    import unicodedata
    raw_all = (site / 'content' / 'posts' / f'{slug}.md').read_text(encoding='utf-8')
    odd = sorted({f'U+{ord(c):04X}' for c in raw_all if unicodedata.category(c) in ('Cf', 'Co', 'Cn') or c in '\u00a0\u00ad\u2000\u2001\u2002\u2003\u2004\u2005\u2006\u2007\u2008\u2009\u200a\u202f\u205f\u3000'})
    if odd: F.append(f'보이지 않는 문자·특수 공백이 있음({", ".join(odd[:6])}) — 지우고 보통 공백으로 바꾸세요')
    # human-voice-writing 스킬의 금지 표현 가운데 위 BAN 에 없는 것
    for b in ('를 통해', '을 통해', '핵심은', '여정'):
        c = sum(1 for p_ in [b_[1] for s_ in doc['sections'] for b_ in s_['blocks'] if b_[0] == 'p'] if b in p_)
        if c: W.append(f'"{b}" 가 {c}개 문단에 있음 — 대부분 지워도 뜻이 그대로입니다')
    paras = [b[1] for s in doc['sections'] for b in s['blocks'] if b[0] == 'p']
    text = '\n'.join(paras) + '\n' + '\n'.join(' '.join(a) for _, a in doc['faq'])
    for b in BAN:
        if b in text: F.append(f'상투적인 표현 "{b}" — 그 문장을 지우거나 구체적인 말로 바꾸세요')
    # 같은 어미가 이어지는 구간(문단 안에서)
    worst = 0
    for p in paras:
        ends = [_ending(x) for x in re.split(r'(?<=[.?!])\s+', p) if len(x.strip()) > 6]; run = 1
        for x, y in zip(ends, ends[1:]):
            run = run + 1 if x == y else 1; worst = max(worst, run)
    if worst >= 4: F.append(f'같은 어미로 끝나는 문장이 {worst}개 이어짐 — 3개를 넘지 않게 문장 길이와 끝맺음을 바꾸세요')
    elif worst == 3: W.append('같은 어미로 끝나는 문장이 3개 이어지는 곳이 있음')
    n_can = text.count('수 있습니다')
    if n_can > 5: F.append(f'"~수 있습니다"가 {n_can}번 — 단정할 수 있는 문장은 단정하고 3번 이하로 줄이세요')
    elif n_can > 3: W.append(f'"~수 있습니다"가 {n_can}번(3번 이하 권장)')
    n_cl = sum(text.count(k) for k in ('중요합니다', '필요합니다', '도움이 됩니다'))
    if n_cl > 4: F.append(f'"중요합니다·필요합니다·도움이 됩니다"로 끝나는 문장이 {n_cl}개 — 무엇이 왜 그런지 적는 문장으로 바꿔 2개 이하로')
    elif n_cl > 2: W.append(f'"중요합니다·필요합니다·도움이 됩니다" {n_cl}개(2개 이하 권장)')
    # 구체성: 절마다 숫자·따옴표로 든 예시 문장·"예를 들어" 가운데 하나는 있어야 한다(표 안의 것도 셈)
    lack = []
    for i, s in enumerate(doc['sections'], 1):
        t = ' '.join(b[1] for b in s['blocks'] if b[0] == 'p') + ' ' + ' '.join(' '.join(map(str, r)) for b in s['blocks'] if b[0] == 'table' for r in b[3])
        if not CONCRETE.search(t): lack.append(i)
    if len(lack) >= 3: F.append(f'소제목 {", ".join(map(str, lack))} 절에 구체적인 예가 없음 — 절마다 따옴표로 든 예시 문장, 원문에 있는 숫자, "예를 들어 …" 장면 가운데 하나를 넣으세요')
    elif lack: W.append(f'소제목 {lack[0]} 절에 구체적인 예(예시 문장·숫자·장면)가 없음')
    # 주제 겹침: 같은 사이트의 다른 글과 제목 핵심어가 겹치는 정도
    mine = _core(meta.get('title', '')); best = (0, '')
    if len(mine) >= 3:
        for md in (site / 'content' / 'posts').glob('*.md'):
            if md.stem == slug: continue
            try: head = md.open(encoding='utf-8').read(400)
            except OSError: continue
            m = re.search(r'^title:\s*(.+)$', head, re.M)
            if not m: continue
            other = _core(m.group(1))
            if len(other) < 3: continue
            r = len(mine & other) / min(len(mine), len(other))
            if r > best[0]: best = (r, m.group(1).strip())
        if best[0] >= 0.75: F.append(f'이 사이트에 제목이 거의 같은 글이 이미 있음({int(best[0]*100)}% 겹침): "{best[1]}" — 독자·상황·질문을 바꿔 다른 각도로 쓰세요')
        elif best[0] >= 0.6: W.append(f'제목 핵심어가 {int(best[0]*100)}% 겹치는 글이 있음: "{best[1]}"')


def main():
    a = sys.argv[1:]; kw = None
    if '--keyword' in a: i = a.index('--keyword'); kw = a[i + 1]; del a[i:i + 2]
    if len(a) != 2: print(__doc__); sys.exit(2)
    site, slug = Path(a[0]).resolve(), a[1]; md = site / 'content' / 'posts' / f'{slug}.md'
    v5 = load_v5(); raw = md.read_text(encoding='utf-8'); doc = v5.parse_v5(raw); meta = doc['meta'] or {}
    F, W = [], []
    if kw is None:
        try: kw = json.loads((site / 'content' / 'company.json').read_text(encoding='utf-8'))['seo']['primary']
        except Exception: kw = ''
    if meta.get('layout') != 'v5': F.append('frontmatter 에 layout: v5 가 없음')
    for k in ('title', 'short_title', 'description', 'category', 'date', 'intro', 'tags'):
        if not meta.get(k): F.append(f'frontmatter {k} 없음')
    intro = doc['intro']; n = nchars(intro)
    if intro and not 120 <= n <= 320: F.append(f'intro {n}자(기준 120~320)')
    F += v5.problems(doc)
    body = 0
    for i, s in enumerate(doc['sections'], 1):
        ps = [b for b in s['blocks'] if b[0] == 'p']; body += sum(nchars(b[1]) for b in ps)
        if not s['heading'].rstrip().endswith('?'): F.append(f'소제목 {i} 이 질문형(?)이 아님: {s["heading"]}')
        if len(ps) < 2: F.append(f'소제목 {i} 문단 {len(ps)}개(2개 이상)')
        if sum(1 for b in s['blocks'] if b[0] == 'table') > 1: F.append(f'소제목 {i} 에 표가 2개 — 표는 서로 다른 절에')
        for b in s['blocks']:
            if b[0] == 'table':
                _, cap, head, rows = b
                if not 2 <= len(head) <= 4: F.append(f'표 칸 수 {len(head)}(2~4)')
                if not 3 <= len(rows) <= 6: F.append(f'표 내용 {len(rows)}줄(3~6)')
                if not cap: W.append('표 제목([표] …) 없음')
                if any(not c for r in rows for c in r): F.append('표에 빈 칸이 있음')
    if body < 1000: F.append(f'소제목 절 문단 합계 {body}자(1,000자 이상, 표·FAQ 제외)')
    if any(b[0] == 'p' and b[1].lstrip().startswith('[표]') for s in doc['sections'] for b in s['blocks']): F.append('`[표] 제목` 다음 줄에 빈 줄이 있어 표 제목이 문단으로 읽힘 — 빈 줄을 지우세요')
    if any(b[0] == 'p' and '|' in b[1] and b[1].count('|') >= 4 for s in doc['sections'] for b in s['blocks']): F.append('표 표기가 문단으로 읽힘 — 머리줄 다음에 | --- | 구분줄이 있는지 확인')
    for q, ans in doc['faq']:
        if not ans or nchars(' '.join(ans)) < 40: F.append(f'FAQ 답이 없거나 짧음: {q}')
        if not q.rstrip().endswith('?'): F.append(f'FAQ 질문이 ?로 끝나지 않음: {q}')
    if len({q for q, _ in doc['faq']}) != len(doc['faq']): F.append('FAQ 질문 중복')
    heads = [s['heading'] for s in doc['sections']]
    if len(set(heads)) != len(heads): F.append('소제목 중복')
    bodytxt = raw.split('\n---\n', 1)[1] if '\n---\n' in raw else ''
    # 머리말(---) 바로 다음 본문은 '## ' 소제목으로 시작해야 한다. 소제목 앞에 문단이 있으면 그 사이트 빌드가 통째로 멈춘다(2026-12-06 jhcommunication06 사례).
    if bodytxt.strip() and not bodytxt.lstrip('\n').startswith('## '): F.append("머리말 다음 첫 줄이 '## ' 소제목이 아님(소제목 앞 문단은 intro 로 옮기거나 첫 소제목 아래로)")
    if re.search(r'https?://|<[a-zA-Z/][^>]*>|!\[', bodytxt): F.append('본문에 링크·HTML·이미지 표기가 있음')
    if re.search(r'^\s*[-*]\s', bodytxt, re.M): W.append('목록(-, *) 표기는 문단으로 합쳐져 보입니다 — 문장이나 표로 쓰세요')
    if kw:
        if kw not in intro: F.append(f'intro 에 대표 키워드 "{kw}" 없음')
        if kw.replace(' ', '') not in [t for t in doc['tags']]: F.append(f'tags 에 대표 키워드 "{kw.replace(" ", "")}" 없음')
    try:
        d = datetime.datetime.fromisoformat(meta.get('date', ''))
        if d.tzinfo is None: F.append('date 에 +09:00 없음')
        elif d > datetime.datetime.now(datetime.timezone.utc): F.append('date 가 미래 시각 — 공개되지 않음')
    except ValueError: F.append('date 형식 오류(YYYY-MM-DDTHH:MM:SS+09:00)')
    quality(site, slug, meta, doc, F, W)
    for w in W: print('WARN', w)
    for f in F: print('FAIL', f)
    print(f'[{"FAIL" if F else "PASS"}] {site.name}/{slug} — v5 구조: 소제목 {len(doc["sections"])} · 표 {sum(1 for s in doc["sections"] for b in s["blocks"] if b[0]=="table")} · FAQ {len(doc["faq"])} · 태그 {len(doc["tags"])} · 본문 {body}자')
    sys.exit(1 if F else 0)

if __name__ == '__main__': main()
