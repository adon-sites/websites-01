# card_nav.py <public> <url,...> : 카드 쪽 맨 위 메뉴 줄 빼기(runbook 26 ①) — 로고·전화만 남긴다
import sys, re
from pathlib import Path
P=Path(sys.argv[1]); n=0
for u in sys.argv[2].split(','):
    f=P/u.strip('/')/'index.html'
    if not f.exists(): f=P/(u.strip('/')+'.html')
    s=f.read_text(encoding='utf-8')
    s2=re.sub(r'<nav class="nav" id="site-nav"[^>]*>.*?</nav>','',s,count=1,flags=re.S)
    if s2==s: s2=re.sub(r'(<header[^>]*>.*?)<nav\b(?![^>]*(sideq|cp-toc))[^>]*>.*?</nav>',r'\1',s,count=1,flags=re.S)
    # 모바일 메뉴 버튼도
    s2=re.sub(r'<button[^>]*(nav-toggle|menu-toggle)[^>]*>.*?</button>','',s2,flags=re.S)
    if s2!=s: f.write_text(s2,encoding='utf-8'); n+=1
print('카드 메뉴 줄 뺌',n)
