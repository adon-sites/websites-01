#!/usr/bin/env python3
"""enrich_hook.py — 빌드 출력의 글 페이지에 형식 보강 v4 를 멱등 적용하고 글별 이미지 2장을 만든다. build_site.py 가 빌드 직후 호출.
usage: enrich_hook.py <sites/<도메인> 경로>
- 생성기(gen)·WP(wp)·마케팅(mkt): HTML 보강(v3 흔적은 걷어내고 v4) + 이미지
- 정적(sitegen): HTML 은 발행 도구(publish_post)가 이미 보강해 커밋하므로 이미지만 생성(images/enrich/, 커밋하지 않음)
설정: tools/deploy/enrich_sites.json (원본 site-ops/tools/enrich/sites.json). 본문 문장·URL 은 바꾸지 않는다."""
import json, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import enrich_post as E

site = Path(sys.argv[1]).resolve()
sj = json.loads((site / 'site.json').read_text(encoding='utf-8'))
domain = sj['domain']
cfg = json.loads((HERE / 'enrich_sites.json').read_text(encoding='utf-8'))
me = cfg.get(domain)
if not me:
    # 보강 설정(enrich_sites.json)이 없는 사이트라도 site.json 에 enrich_images 가 있으면, 이미 보강돼 올라온 글(<!-- enrich:v4 -->)의
    # 그림 2장만 만든다(2026-12-04: 버전2 사이트의 자동 발행 글 그림이 깨지던 것). 홈·기존 글·제목은 건드리지 않는다.
    ei = sj.get('enrich_images')
    if not ei or not ei.get('keyword'):
        print(f'[{domain}] enrich: 설정 없음 → 건너뜀'); sys.exit(0)
    import tempfile
    out = site / sj['dist']
    files = [p for p in sorted(out.glob(ei.get('post_glob') or 'journal/*/index.html')) if '<!-- enrich:v4 -->' in p.read_text(encoding='utf-8')]
    if not files:
        print(f'[{domain}] enrich: 그림 만들 글 없음'); sys.exit(0)
    tf = Path(tempfile.mkdtemp()) / 'sites.json'
    tf.write_text(json.dumps({domain: dict(ei, type='sitegen')}, ensure_ascii=False), encoding='utf-8')
    r = subprocess.run([sys.executable, str(HERE / 'make_images.py'), str(tf), domain, str(out)] + [str(p) for p in files], capture_output=True, text=True)
    print(f'[{domain}] enrich: 그림만 만듦(글 {len(files)}편) ' + (r.stdout.strip() or r.stderr.strip()[-500:]))
    sys.exit(r.returncode)
out = site / sj['dist']
glob_pat = me.get('post_glob') or 'journal/*/index.html'
files = sorted(out.glob(glob_pat))
done = skipped = 0
if me.get('type') in ('gen', 'wp', 'mkt'):
    pk = site / '.post_kw.json'   # 마케팅: title_hook 이 정한 글별 주제 키워드(없으면 사이트 키워드)
    post_kw = json.loads(pk.read_text(encoding='utf-8')) if pk.is_file() else {}
    for p in files:
        s = p.read_text(encoding='utf-8')
        slug_ = p.parent.name if p.name == "index.html" else p.stem
        cfg_ = dict(cfg, **{domain: dict(me, keyword=post_kw[slug_])}) if post_kw.get(slug_) else cfg
        new, ch = E.enrich_fit(s, cfg_, domain, slug_, me["spec"])
        if ch: p.write_text(new, encoding='utf-8'); done += 1
        else: skipped += 1
    print(f'[{domain}] enrich v4: 보강 {done} · 건너뜀(이미 보강/글 아님) {skipped}')
r = subprocess.run([sys.executable, str(HERE / 'make_images.py'), str(HERE / 'enrich_sites.json'), domain, str(out)] + [str(p) for p in files], capture_output=True, text=True)
print(r.stdout.strip() or r.stderr.strip()[-500:])
sys.exit(r.returncode)
