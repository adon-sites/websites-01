#!/usr/bin/env python3
"""r2_sync.py — 빌드 출력 폴더를 R2 `sites/<host>/` 로 동기화 (GitHub Actions 에서 실행; SCALE_DESIGN §5)

usage: r2_sync.py --host <도메인> --out <출력 폴더> [--bucket sites] [--dry-run] [--no-purge] [--check-live]
env:   CLOUDFLARE_API_TOKEN, CLOUDFLARE_ACCOUNT_ID  (Actions Secrets)
       R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY (선택, R2 API 토큰의 S3 자격) — 있으면 S3 API 로 병렬 업로드(REST 한도 회피)

순서: ① 출력 폴더 검사(0바이트·빈 HTML·index.html 유무 → 하나라도 걸리면 업로드 없이 exit 2)
      ② 로컬 manifest(sha256) 계산 → R2 의 sites/<host>/manifest.json 과 비교
      ③ 바뀐/새 파일만 PUT, 사라진 파일 DELETE (병렬 16)
      ④ manifest.json 업로드
      ⑤ 바뀐 html/xml/txt URL 만 Cloudflare 캐시 purge (존이 이 계정에 있을 때만; 없으면 건너뛰고 알림)
      ⑥ --check-live: 바뀐 HTML URL 을 https 로 받아 업로드한 해시와 같은지 확인(전환 전엔 Pages 가 응답하므로 경고만)
멱등: 같은 출력이면 ③④ 는 0건.  --dry-run: API 호출 없이 계획만 출력.
R2 객체 REST API: PUT/GET/DELETE /accounts/{account}/r2/buckets/{bucket}/objects/{key}
"""
import argparse, hashlib, json, mimetypes, os, re, sys, threading, time, urllib.parse
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import requests

API = 'https://api.cloudflare.com/client/v4'
TYPES = {'.html': 'text/html; charset=utf-8', '.xml': 'application/xml; charset=utf-8', '.txt': 'text/plain; charset=utf-8',
         '.css': 'text/css; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.json': 'application/json; charset=utf-8',
         '.svg': 'image/svg+xml', '.webp': 'image/webp', '.avif': 'image/avif', '.ico': 'image/x-icon', '.woff2': 'font/woff2', '.woff': 'font/woff',
         '.webmanifest': 'application/manifest+json'}
PURGE_EXT = {'.html', '.xml', '.txt', '.json'}
SKIP_NAMES = {'.DS_Store', 'Thumbs.db', '.nojekyll'}  # .nojekyll 은 GitHub Pages 전용 0바이트 표식 → 업로드 대상 아님


def note(level, msg):
    print(msg)
    if os.environ.get('GITHUB_ACTIONS'): print(f'::{level}::{msg}')


def ctype(p: Path):
    return TYPES.get(p.suffix.lower()) or mimetypes.guess_type(str(p))[0] or 'application/octet-stream'


HOME_MARK = b'<!-- home:v1 -->'
HOME_VOLATILE = re.compile(rb'<!-- home:latest -->.*?<!-- /home:latest -->|<meta property="article:modified_time"[^>]*><!-- home:mtime -->', re.S)
def local_manifest(out: Path):
    m = {}
    for p in sorted(out.rglob('*')):
        if not p.is_file() or p.name in SKIP_NAMES or '__pycache__' in p.parts: continue
        rel = p.relative_to(out).as_posix()
        data = p.read_bytes()
        m[rel] = {'sha256': hashlib.sha256(data).hexdigest(), 'size': p.stat().st_size}
        if rel == 'index.html' and HOME_MARK in data:
            # 첫 페이지 보강(home_hook.py): '최근 글 6개' 구간과 수정 시각은 발행 때마다 바뀌므로, 그 둘을 뺀 내용의 해시(stable)로 보호 여부를 본다.
            m[rel]['stable'] = hashlib.sha256(HOME_VOLATILE.sub(b'', data)).hexdigest()
    return m


def sanity(out: Path, m: dict):
    """0바이트, <html 없는 .html, index.html 부재 → 오류 목록"""
    errs = []
    if 'index.html' not in m: errs.append('index.html 없음')
    for rel, v in m.items():
        if v['size'] == 0: errs.append(f'0바이트: {rel}')
        elif rel.endswith('.html'):
            head = (out / rel).read_bytes()[:4096].lower()
            if b'<html' not in head and not (re.fullmatch(r'naver[0-9a-f]{32}\.html', rel) and head.startswith(b'naver-site-verification:')) and not (re.fullmatch(r'google[0-9a-f]{16}\.html', rel) and head.startswith(b'google-site-verification:')): errs.append(f'빈 HTML(<html 없음): {rel}')   # 서치어드바이저 소유 확인 파일(한 줄 텍스트)은 예외
    return errs


# ---- 보호 파일 불변 검증 (P1, 2026-11-02; 11-02 23:10 deny-list 로 전환) ----
# 발행 push 가 바꾸면 안 되는 "보호 파일"이 직전 manifest 와 달라지면(신규·변경·삭제) 업로드 전에 실패한다.
# 보호 파일 = 홈 index.html + 정적 자산(_headers·robots·css·images 등) + 사이트 static/ 덮어쓰기 폴더의 파일 전부(스냅샷 보존 대상)
#   + site.json `protected_paths`(추가). 글·목록·허브·rss·sitemap 은 생성기마다 경로가 달라(blog/ journal/ articles/ category/ treatments/ …) 보호하지 않는다.
#   예외(2026-11-18 글 형식 보강 v4): static/ 안의 옛 글(post_url 첫 경로 아래 .html)과 images/enrich/(글별 생성 이미지)는 글에 속하므로 보호하지 않는다.
# site.json `publish_paths` 가 있으면 반대로 "그 밖은 전부 보호" allow-list 모드. 첫 업로드(manifest 없음) 생략, ALLOW_PROTECTED_CHANGE=true 면 경고만.
import fnmatch, re
PROTECT_DEFAULT = ['index.html', '_headers', '_redirects', 'robots.txt', 'favicon.ico', '*.css', 'images/**', 'assets/**', 'css/**', 'js/**', 'fonts/**', 'img/**', 'static/**']

def _match(rel, patterns):
    for pat in patterns:
        if pat.endswith('/**'):
            if rel.startswith(pat[:-3] + '/'): return True
        elif fnmatch.fnmatchcase(rel, pat): return True
    return False

def protected_check(host, out: Path, m: dict, old: dict):
    """반환: (실패 목록, 설명). old 가 비어 있으면(첫 업로드) 검사 생략."""
    sj = out.parent / 'site.json'; j = {}
    if sj.is_file():
        try: j = json.loads(sj.read_text(encoding='utf-8'))
        except Exception: j = {}
    allow = j.get('publish_paths')
    if allow:  # allow-list 모드
        is_protected = lambda rel: not _match(rel, allow); desc = f'allow {allow}'
    else:
        pats = list(PROTECT_DEFAULT) + list(j.get('protected_paths') or [])
        static_dir = out.parent / (j.get('static_dir') or 'static'); static_files = set()
        if static_dir.is_dir():
            static_files = {p.relative_to(static_dir).as_posix() for p in static_dir.rglob('*') if p.is_file()}
            # static/ 에 들어 있는 옛 글(blog/<slug>/index.html 등)은 글이므로 보호하지 않는다(글 형식 보강이 매 빌드 때 글을 바꿈). post_url 의 첫 경로(blog·journal…) 아래 .html 만 제외.
            pm = re.match(r'^/([A-Za-z0-9_-]+)/<slug>', j.get('post_url') or '')
            if pm: static_files = {f for f in static_files if not (f.startswith(pm.group(1) + '/') and f.endswith('.html'))}
        # images/enrich/ = 글 형식 보강 v4 가 글마다 빌드 때 만드는 글 이미지(<slug>-1.webp·-2.webp) — 글에 딸린 파일이라 보호하지 않는다.
        is_protected = lambda rel: not rel.startswith('images/enrich/') and (rel in static_files or _match(rel, pats)); desc = f'protect {pats} + static/ {len(static_files)}개 (images/enrich/ 제외)'
    if not old: return [], desc
    bad = []
    for k, v in m.items():
        if k == 'manifest.json' or not is_protected(k): continue
        if k not in old: bad.append(f'신규 {k}')
        elif k == 'index.html' and v.get('stable'):
            # 보강된 홈: 직전 배포도 보강본이면 stable 끼리 비교(최근 글만 바뀐 것은 통과). 직전이 보강 전이면 첫 적용이므로 통과(2026-11-19 사용자 지시로 54곳 일괄 적용).
            if old[k].get('stable') and old[k]['stable'] != v['stable']: bad.append(f'변경 {k} (최근 글 구간 밖)')
            elif not old[k].get('stable'): print(f'[{host}] 첫 페이지 보강(home v1) 첫 적용 — 보호 검사 통과')
        elif old[k].get('sha256') != v['sha256']: bad.append(f'변경 {k}')
    for k in old:
        if k not in m and k != 'manifest.json' and is_protected(k): bad.append(f'삭제 {k}')
    return bad, desc


class RateLimiter:
    """Cloudflare REST API 전역 한도(5분 1,200회)를 넘지 않도록 초당 N회로 제한"""
    def __init__(self, per_sec=3.0): self.gap = 1.0 / per_sec; self.lock = threading.Lock(); self.next = 0.0
    def wait(self):
        with self.lock:
            now = time.monotonic(); t = max(now, self.next); self.next = t + self.gap
        if t > now: time.sleep(t - now)


class R2:
    """R2 객체 접근. S3 자격(R2_ACCESS_KEY_ID/R2_SECRET_ACCESS_KEY)이 있으면 S3 API(한도 없음, 병렬), 없으면 REST API(속도 제한)."""
    def __init__(self, account, bucket, token):
        self.base = f'{API}/accounts/{account}/r2/buckets/{bucket}/objects/'
        self.s = requests.Session(); self.s.headers['Authorization'] = f'Bearer {token}'
        self.account = account; self.token = token; self.bucket = bucket; self.rl = RateLimiter(3.0)
        self.s3 = None
        ak, sk = os.environ.get('R2_ACCESS_KEY_ID'), os.environ.get('R2_SECRET_ACCESS_KEY')
        if ak and sk:
            import boto3
            from botocore.config import Config
            self.s3 = boto3.client('s3', endpoint_url=f'https://{account}.r2.cloudflarestorage.com', aws_access_key_id=ak, aws_secret_access_key=sk,
                                   region_name='auto', config=Config(max_pool_connections=32, retries={'max_attempts': 5, 'mode': 'standard'}))

    def url(self, key): return self.base + urllib.parse.quote(key, safe='/')

    RETRY_BUDGET = 600   # 한 사이트 업로드에서 오류 재시도는 처음 오류부터 10분까지만(사용자 2026-11-27). 넘으면 남은 요청은 바로 실패 → 그 사이트만 실패하고 줄을 넘긴다
    first_err = None; last_err = 0.0

    def _over(self):
        return self.first_err is not None and time.monotonic() - self.first_err > self.RETRY_BUDGET

    def _mark(self, ok):
        t = time.monotonic()
        if ok:
            if self.first_err is not None and t - self.last_err > 120: self.first_err = None   # 2분 넘게 오류가 없으면 풀린 것으로 본다
        else:
            if self.first_err is None: self.first_err = t
            self.last_err = t

    def _retry(self, fn, tries=8):
        last = None
        for i in range(tries):
            if self._over(): raise RuntimeError('업로드 재시도 10분 초과 — 이 사이트는 실패로 처리(다음 배포에서 다시 올림)')
            self.rl.wait()
            try: r = fn()
            except requests.exceptions.RequestException as e:  # 연결 끊김(RemoteDisconnected 등)도 재시도 — 1건 실패로 사이트 전체 업로드가 무효가 되지 않게
                last = e; self._mark(False); time.sleep(min(60, 5 * (i + 1))); continue
            if r.status_code < 500 and r.status_code != 429: self._mark(True); return r
            self._mark(False)
            ra = r.headers.get('Retry-After'); time.sleep(float(ra) if ra and ra.isdigit() else min(60, 5 * (i + 1)))
        if last is not None and 'r' not in locals(): raise last
        return r

    def get(self, key):
        if self.s3:
            try: return self.s3.get_object(Bucket=self.bucket, Key=key)['Body'].read()
            except self.s3.exceptions.NoSuchKey: return None
            except Exception as e:
                if 'NoSuchKey' in str(e) or '404' in str(e): return None
                raise
        r = self._retry(lambda: self.s.get(self.url(key)))
        return r.content if r.status_code == 200 else None

    def put(self, key, data: bytes, content_type):
        if self.s3: self.s3.put_object(Bucket=self.bucket, Key=key, Body=data, ContentType=content_type); return
        r = self._retry(lambda: self.s.put(self.url(key), data=data, headers={'Content-Type': content_type}))
        if r.status_code not in (200, 201): raise RuntimeError(f'PUT {key} → {r.status_code} {r.text[:200]}')

    def delete(self, key):
        if self.s3: self.s3.delete_object(Bucket=self.bucket, Key=key); return
        r = self._retry(lambda: self.s.delete(self.url(key)))
        if r.status_code not in (200, 204, 404): raise RuntimeError(f'DELETE {key} → {r.status_code} {r.text[:200]}')

    def zone_id(self, host):
        self.rl.wait(); r = self.s.get(f'{API}/zones', params={'name': host, 'status': 'active'})
        res = r.json().get('result') or []
        return res[0]['id'] if res else None

    def purge(self, zone, urls):
        for i in range(0, len(urls), 30):  # 요청당 30 URL (Free 플랜 한도)
            r = self._retry(lambda: self.s.post(f'{API}/zones/{zone}/purge_cache', json={'files': urls[i:i + 30]}))
            if r.status_code != 200: raise RuntimeError(f'purge → {r.status_code} {r.text[:200]}')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--host', required=True); ap.add_argument('--out', required=True); ap.add_argument('--bucket', default='sites')
    ap.add_argument('--dry-run', action='store_true'); ap.add_argument('--no-purge', action='store_true'); ap.add_argument('--check-live', action='store_true')
    ap.add_argument('--workers', type=int, default=16)
    a = ap.parse_args()
    out = Path(a.out).resolve(); host = a.host.lower(); prefix = f'sites/{host}/'
    if not out.is_dir(): print(f'출력 폴더 없음: {out}'); sys.exit(2)

    m = local_manifest(out)
    errs = sanity(out, m)
    if errs:
        note('error', f'[{host}] 출력 검사 실패 {len(errs)}건 — 업로드 중단: ' + '; '.join(errs[:5])); [print('  -', e) for e in errs[:30]]; sys.exit(2)
    print(f'[{host}] 로컬 파일 {len(m)}개, 검사 통과')

    token = os.environ.get('CLOUDFLARE_API_TOKEN'); account = os.environ.get('CLOUDFLARE_ACCOUNT_ID')
    if not a.dry_run and not (token and account):
        print('CLOUDFLARE_API_TOKEN / CLOUDFLARE_ACCOUNT_ID 가 없습니다 (Actions Secrets)'); sys.exit(2)
    r2 = None if a.dry_run else R2(account, a.bucket, token)
    if r2 and not r2.s3 and a.workers > 4: a.workers = 4
    if r2: print(f'[{host}] 업로드 경로: {"S3 API" if r2.s3 else "REST API(초당 3회 제한)"} · 스레드 {a.workers}')

    old = {}
    if r2:
        raw = r2.get(prefix + 'manifest.json')
        if raw:
            try: old = json.loads(raw).get('files', {})
            except Exception: old = {}
    changed = [k for k, v in m.items() if old.get(k, {}).get('sha256') != v['sha256']]
    removed = [k for k in old if k not in m]
    print(f'[{host}] 변경/신규 {len(changed)}개, 삭제 {len(removed)}개, 유지 {len(m) - len(changed)}개' + (' (dry-run: R2 manifest 미조회)' if a.dry_run else ''))
    bad, desc = protected_check(host, out, m, old)
    if bad:
        allow = os.environ.get('ALLOW_PROTECTED_CHANGE', '').lower() == 'true'
        msg = f'[{host}] 보호 파일 변경 {len(bad)}건({desc}): ' + '; '.join(bad[:8]) + (' …' if len(bad) > 8 else '')
        if allow: note('warning', msg + ' — ALLOW_PROTECTED_CHANGE=true 로 통과')
        else:
            note('error', msg + ' — 업로드 중단 (의도한 변경이면 workflow_dispatch allow_protected_change=true 로 재배포)'); [print('  !', b) for b in bad[:50]]; sys.exit(3)
    elif old: print(f'[{host}] 보호 파일 불변 확인 ({desc}; 변경 0)')
    if a.dry_run:
        print(f'[{host}] digest', hashlib.sha256('\n'.join(f'{k}:{v["sha256"]}' for k, v in sorted(m.items())).encode()).hexdigest()[:16])
        for k in changed[:20]: print('  +', k)
        for k in removed[:20]: print('  -', k)
        return

    failures = []
    with ThreadPoolExecutor(max_workers=a.workers) as ex:
        futs = {ex.submit(r2.put, prefix + k, (out / k).read_bytes(), ctype(out / k)): ('put', k) for k in changed}
        futs.update({ex.submit(r2.delete, prefix + k): ('del', k) for k in removed})
        done = 0
        for f in as_completed(futs):
            op, k = futs[f]
            try: f.result(); done += 1
            except Exception as e: failures.append(f'{op} {k}: {e}')
            if done % 200 == 0: print(f'  … {done}/{len(futs)}')
    if failures:
        note('error', f'[{host}] 업로드 실패 {len(failures)}건 — manifest 갱신 안 함: ' + '; '.join(failures[:3])); [print('  -', x) for x in failures[:20]]; sys.exit(1)

    manifest = {'host': host, 'generated_at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'commit': os.environ.get('GITHUB_SHA', ''), 'files': m}
    r2.put(prefix + 'manifest.json', json.dumps(manifest, ensure_ascii=False).encode(), 'application/json; charset=utf-8')
    if os.environ.get('SOURCE_FP'):   # 배포 입력 지문(source_fp.py) — plan.py --skip-deployed 가 같은 입력의 재배포를 건너뛰는 데 쓴다
        try: r2.put(prefix + '.source', os.environ['SOURCE_FP'].encode(), 'text/plain; charset=utf-8')
        except Exception as e: print(f'[{host}] .source 기록 실패(무시): {e}')
    digest = hashlib.sha256('\n'.join(f'{k}:{v["sha256"]}' for k, v in sorted(m.items())).encode()).hexdigest()[:16]
    note('notice', f'[{host}] 파일 {len(m)}개 검사 통과 · 업로드 {len(changed)} · 삭제 {len(removed)} · 유지 {len(m) - len(changed)} · 보호 파일 변경 0 · manifest 갱신 ({os.environ.get("GITHUB_SHA", "")[:7]}) · digest {digest}')

    purge_keys = [k for k in changed + removed if Path(k).suffix.lower() in PURGE_EXT]
    urls = []
    for k in purge_keys:
        p = '/' + k
        if p.endswith('/index.html'): p = p[:-len('index.html')]
        elif p == '/index.html': p = '/'
        urls.append(f'https://{host}' + urllib.parse.quote(p, safe='/'))
    if urls and not a.no_purge:
        zone = r2.zone_id(host)
        if zone: r2.purge(zone, urls); note('notice', f'[{host}] purge {len(urls)} URL')
        else: note('notice', f'[{host}] 존이 이 계정에 없어 purge 생략 ({len(urls)} URL)')

    if a.check_live and changed:
        bad = 0
        for k in [k for k in changed if k.endswith('.html')][:50]:
            p = '/' + k; p = p[:-len('index.html')] if p.endswith('/index.html') else p
            try:
                r = requests.get(f'https://{host}' + urllib.parse.quote(p, safe='/'), timeout=20, headers={'Cache-Control': 'no-cache'})
                ok = r.status_code == 200 and hashlib.sha256(r.content).hexdigest() == m[k]['sha256']
            except Exception as e: ok = False; r = None
            if not ok: bad += 1; print(f'  live 불일치: {p} ({r.status_code if r is not None else "err"})')
        print(f'[{host}] live 확인: 불일치 {bad}건 (전환 전이면 Pages 응답이라 정상)')


if __name__ == '__main__':
    main()
