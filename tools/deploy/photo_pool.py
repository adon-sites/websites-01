#!/usr/bin/env python3
"""photo_pool.py — 새 글 구조(v5) 글의 이미지 7장을 전부 '실사 사진 + 글자'로 만든다(2026-12-02 사용자 승인 "좋다 배포해").
대상: photo_sets.json 의 pool2.from 이후 날짜의 v5 글만. 그 앞의 글은 예전 방식 그대로(이미 나간 글의 이미지는 바꾸지 않는다).
이미지: -1 대표 · -2…-6 소제목 5개 앞 · -7 자주 묻는 질문 앞. 사진은 photos2/(pool.json), 글자는 왼쪽 64~504px.
문구: 이름표(분류) + 제목(소제목) + 요약 한 줄. md frontmatter 에 img_subs(요약 7개, ' | ' 구분)·img_tags(이름표 7개)가 있으면 그것을 쓰고, 없으면 그 절의 첫 문장에서 만든다.
사진 고르기: 글 주제(진료과·건강)가 있으면 대표·2번·4번 소제목은 그 주제 사진, 나머지는 마케팅 업무 사진. 주제가 없으면 전부 업무 사진.
            한 글 안에서 같은 사진 없음, 같은 사이트에서는 한 번 쓴 사진을 다시 쓰지 않음(모자라면 그 글은 기존 방식). 날짜순으로 정하므로 새 글이 늘어도 앞 글의 사진은 바뀌지 않는다."""
import hashlib, json, os, re
from collections import deque
from pathlib import Path
from PIL import Image, ImageDraw
HERE = Path(__file__).resolve().parent
DIR = HERE / 'photos2'
CODE = 'pool2-5'   # 그림이 달라지는 수정을 할 때만 바꾼다(이미지 캐시 키)
W, H = 1200, 675
N_IMG = 7
WORK = ['01', '02', '03', '04', '05', '06', '07', '08']
HEALTH = ['21', '16', '19', '14', '15', '20']   # 진료과가 정해지지 않는 건강 글
EXTRA = [  # photo_cards.DEPT 보다 먼저 보는 새 주제(20~24)
    (('탈모', '두피', '모발'), '22'), (('식단', '영양', '식사', '식습관'), '20'), (('물리치료', '재활', '도수치료', '통증'), '23'),
    (('내과', '혈압', '당뇨', '소화', '감기', '만성질환'), '21'), (('소아', '어린이', '아이 ', '가족 건강', '육아'), '24'),
]

def cfg_from():
    v = os.environ.get('POOL2_FROM')
    if v: return v
    try: return (json.loads((HERE / 'photo_sets.json').read_text(encoding='utf-8')).get('pool2') or {}).get('from') or ''
    except Exception: return ''

def n_photos(date):
    """그 글에 쓰는 사진 장수: two_from 이후 글은 2장(대표·자주 묻는 질문), 그 앞(from~two_from)은 7장."""
    v = os.environ.get('POOL2_TWO_FROM')
    if v is None:
        try: v = (json.loads((HERE / 'photo_sets.json').read_text(encoding='utf-8')).get('pool2') or {}).get('two_from') or ''
        except Exception: v = ''
    return 2 if (v and date >= v) else N_IMG

def is_new(date):
    f = cfg_from(); return bool(f and date and date >= f)

def topic(domain, cat, title, date):
    import photo_cards as PC
    t = f'{title or ""} '
    for words, n in EXTRA:
        if any(w in t for w in words): return n
    return PC.topic_of(domain, cat, title, date)

def assign(domain, posts):
    """posts: [(slug, date, category, title)] → {slug: [사진 id 7개]} (pool2.from 이후 글만, 날짜순)."""
    import photo_cards as PC
    pj = json.loads((DIR / 'pool.json').read_text(encoding='utf-8')); base = pj['pool']; batches = sorted(pj.get('batches') or [], key=lambda b_: b_['at'])
    def pool_at(date):   # 글 날짜보다 앞선 추가분까지만 — 사진을 더 넣어도 앞 글의 사진은 그대로
        out_ = {t: list(v) for t, v in base.items()}
        for b_ in batches:
            if b_['at'] <= date:
                for t, v in b_['add'].items(): out_.setdefault(t, []).extend(v)
        return out_
    todo = sorted((p for p in posts if is_new(p[1])), key=lambda p: (p[1], p[0]))
    recent = set(); out = {}   # 같은 사이트에서는 한 번 쓴 사진을 다시 쓰지 않는다(2026-12-02 사용자 "중복으로 쓰면 안 쓰는 것만 못해"). 모자라면 그 글은 사진 방식을 쓰지 않는다.
    for slug, date, cat, title in todo:
        pool = pool_at(date)
        dep = topic(domain, cat, title, date)
        h = lambda k: hashlib.md5((slug + k).encode()).hexdigest()
        wt = PC.work_topics(cat); work = wt + sorted((t for t in WORK if t not in wt), key=h)
        if '법률' in (cat or '') or '노무' in (cat or '') or '행정' in (cat or ''): work = ['25'] + work
        if dep == 'H': deps = sorted(HEALTH, key=h)
        elif dep: deps = [dep]
        else: deps = []
        slots = []   # 슬롯마다 주제 후보 순서
        wi = di = 0
        nph = n_photos(date)
        for i in range(nph):
            if deps and i in ((0,) if nph == 2 else (0, 2, 4)): slots.append([deps[di % len(deps)]] + work); di += 1
            else: slots.append([work[(wi + j) % len(work)] for j in range(len(work))]); wi += 1
        used = []
        for ts in slots:
            k = None
            ex = recent | set(used)
            for t in ts:
                cand = [x for x in pool.get(t, []) if x not in ex]
                if cand: k = min(cand, key=h); break
            used.append(k)
        if all(used): out[slug] = used; recent.update(used)
        else: out[slug] = [None] * nph   # 안 쓴 사진이 모자람 → 이 글은 기존 방식(사진을 아끼려고 일부만 쓰지 않는다)
    return out

def _first_sentence(text):
    m = re.match(r'.+?[.!?](?=\s|$)', text or ''); return (m.group(0) if m else (text or '')).strip()

def texts(doc, kw):
    """doc = layout_v5.parse_v5 결과 → [(이름표, 제목, 요약)] 7개."""
    meta = doc['meta']; cat = meta.get('category') or kw
    split = lambda k: [x.strip() for x in (meta.get(k) or '').split('|') if x.strip()]
    subs, tags = split('img_subs'), split('img_tags')
    rows = [(cat, meta.get('short_title') or meta.get('title') or '', _first_sentence(doc['intro']))]
    for s in doc['sections'][:5]:
        p = next((b[1] for b in s['blocks'] if b[0] == 'p'), ''); rows.append((cat, s['heading'], _first_sentence(p)))
    while len(rows) < 6: rows.append((cat, meta.get('title') or '', ''))
    rows.append(('자주 묻는 질문', (doc['faq'][0][0] if doc['faq'] else '자주 묻는 질문'), f'자주 받는 질문 {len(doc["faq"])}가지를 정리했습니다' if doc['faq'] else ''))
    out = []
    for i, (tag, title, sub) in enumerate(rows):
        if len(subs) == N_IMG and len(subs[i]) <= 40: sub = subs[i]
        if len(tags) == N_IMG and len(tags[i]) <= 12: tag = tags[i]
        out.append((tag, title, sub))
    return out

def _wrap(d, text, f, mw):
    out = []; cur = ''
    for w in text.split(' '):
        x = (cur + ' ' + w).strip()
        if d.textlength(x, font=f) <= mw: cur = x
        else:
            if cur: out.append(cur)
            while d.textlength(w, font=f) > mw:
                k = len(w)
                while k > 1 and d.textlength(w[:k], font=f) > mw: k -= 1
                out.append(w[:k]); w = w[k:]
            cur = w
    if cur: out.append(cur)
    return out

def fit_of(photo_id):
    """pool.json fit[사진] — 왼쪽 빈 공간이 좁은 사진의 글자 폭(숫자) 또는 'b'(아래 띠). 없으면 None(기본 440px)."""
    global _FIT
    if _FIT is None: _FIT = json.loads((DIR / 'pool.json').read_text(encoding='utf-8')).get('fit') or {}
    return _FIT.get(photo_id)
_FIT = None

def card_fit(photo_id, tag, title, sub, fit):
    """글자 위치를 사진에 맞춘 판: fit=숫자 → 왼쪽 글자 폭을 그만큼으로 줄임, fit='b' → 사진 아래 띠에 글자."""
    import make_images as M
    im = Image.open(DIR / f'{photo_id}.jpg').convert('RGB')
    if im.size != (W, H): im = im.resize((W, H), Image.LANCZOS)
    fade = Image.new('L', (W, H), 0); d = ImageDraw.Draw(fade)
    if fit == 'b':   # 아래 띠: 흰 바탕을 진하게 깔고 제목을 크게(가독성 우선, 2026-12-02 사용자 "글씨만 잘 보이면 됨")
        fs = M.font(M.FONT_R, 31); s_ = sub or ''
        while s_ and d.textlength(s_, font=fs) > W - 190: s_ = s_[:-2] + '…'
        size = 58
        while True:
            ft = M.font(M.FONT_B, size); ls = _wrap(d, title, ft, W - 128)
            if len(ls) <= 1 or size <= 48: break
            size -= 2
        ls = ls[:2]; lh = int(size * 1.28)
        band = 16 + 38 + 10 + lh * len(ls) + (8 + 42 if s_ else 0) + 16; y0 = H - band
        for y in range(max(0, y0 - 50), H): d.line([0, y, W, y], fill=158 if y >= y0 else int(158 * (y - (y0 - 50)) / 50))   # 흰 바탕 약 62%, 낮은 띠(2026-12-02 사용자)
        im.paste(Image.new('RGB', (W, H), '#ffffff'), (0, 0), fade); d = ImageDraw.Draw(im)
        y = y0 + 16; fp = M.font(M.FONT_B, 23)
        d.rounded_rectangle([64, y, 64 + d.textlength(tag, font=fp) + 36, y + 38], radius=19, fill='#1f4a70'); d.text((82, y + 19), tag, font=fp, fill='#ffffff', anchor='lm'); y += 38 + 10
        for l in ls: d.text((64, y), l, font=ft, fill='#141b26', stroke_width=3, stroke_fill='#ffffff'); y += lh
        if s_: y += 8; d.rectangle([64, y + 17, 104, y + 22], fill='#f0b429'); d.text((118, y), s_, font=fs, fill='#1b222d', stroke_width=2, stroke_fill='#ffffff')
        return im
    tw = int(fit); edge = 64 + tw - 20
    for x in range(W): d.line([x, 0, x, H], fill=240 if x < edge else max(0, int(240 * (1 - (x - edge) / 150))))
    im.paste(Image.new('RGB', (W, H), '#ffffff'), (0, 0), fade); d = ImageDraw.Draw(im)
    size = 52
    while True:
        ft = M.font(M.FONT_B, size); ls = _wrap(d, title, ft, tw)
        if len(ls) <= 4 or size <= 36: break
        size -= 2
    if len(ls) > 5: ls = ls[:5]; ls[-1] = ls[-1][:-1] + '…'
    fs = M.font(M.FONT_R, 24); sl = _wrap(d, sub, fs, tw) if sub else []
    if len(sl) > 3: sl = sl[:3]; sl[2] = sl[2][:-1].rstrip() + '…'
    lh = int(size * 1.3); tot = 42 + 30 + lh * len(ls) + (18 + 6 + 20 + 31 * len(sl) if sl else 0); y = (H - tot) // 2
    fp = M.font(M.FONT_B, 21)
    while d.textlength(tag, font=fp) > tw - 36 and fp.size > 14: fp = M.font(M.FONT_B, fp.size - 1)
    d.rounded_rectangle([64, y, 64 + d.textlength(tag, font=fp) + 36, y + 42], radius=21, fill='#1f4a70'); d.text((82, y + 21), tag, font=fp, fill='#ffffff', anchor='lm'); y += 42 + 30
    for l in ls: d.text((64, y), l, font=ft, fill='#1c2430'); y += lh
    if sl:
        y += 18; d.rectangle([64, y, 124, y + 6], fill='#f0b429'); y += 6 + 20
        for l in sl: d.text((64, y), l, font=fs, fill='#3d4654'); y += 31
    return im

_FADE = None
def card(photo_id, tag, title, sub):
    import make_images as M
    global _FADE
    im = Image.open(DIR / f'{photo_id}.jpg').convert('RGB')
    if im.size != (W, H): im = im.resize((W, H), Image.LANCZOS)
    if _FADE is None:
        _FADE = Image.new('L', (W, H), 0); d = ImageDraw.Draw(_FADE)
        for x in range(W): d.line([x, 0, x, H], fill=240 if x < 430 else max(0, int(240 * (1 - (x - 430) / 190))))
    im.paste(Image.new('RGB', (W, H), '#ffffff'), (0, 0), _FADE); d = ImageDraw.Draw(im)
    size = 58
    while True:
        ft = M.font(M.FONT_B, size); ls = _wrap(d, title, ft, 440)
        if len(ls) <= 3 or size <= 38: break
        size -= 4
    if len(ls) > 4: ls = ls[:4]; ls[-1] = ls[-1][:-1] + '…'
    fs = M.font(M.FONT_R, 25); sl = _wrap(d, sub, fs, 430) if sub else []
    if len(sl) > 2:
        sl = sl[:2]
        while sl[1] and d.textlength(sl[1] + '…', font=fs) > 430: sl[1] = sl[1][:-1]
        sl[1] = sl[1].rstrip() + '…'
    lh = int(size * 1.3); tot = 46 + 34 + lh * len(ls) + (20 + 6 + 22 + 34 * len(sl) if sl else 0); y = (H - tot) // 2
    fp = M.font(M.FONT_B, 23)
    while d.textlength(tag, font=fp) > 380 and fp.size > 16: fp = M.font(M.FONT_B, fp.size - 2)
    d.rounded_rectangle([64, y, 64 + d.textlength(tag, font=fp) + 40, y + 46], radius=23, fill='#1f4a70'); d.text((84, y + 23), tag, font=fp, fill='#ffffff', anchor='lm'); y += 46 + 34
    for l in ls: d.text((64, y), l, font=ft, fill='#1c2430'); y += lh
    if sl:
        y += 20; d.rectangle([64, y, 124, y + 6], fill='#f0b429'); y += 6 + 22
        for l in sl: d.text((64, y), l, font=fs, fill='#3d4654'); y += 34
    return im
