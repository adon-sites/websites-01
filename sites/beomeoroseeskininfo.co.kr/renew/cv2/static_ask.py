# 카드 페이지 끝 체크 상자(runbook 30): static_ask.py <public> <ask.json>
import sys, json, html, re
from pathlib import Path
P=Path(sys.argv[1]); A=json.load(open(sys.argv[2]))
CSS='.cp-ask{margin:34px 0 26px}.cp-ask h2{display:block!important;font-size:1.35rem;margin:0 0 14px;text-align:center}.cp-ask ul{list-style:none;margin:0;padding:10px 24px;background:#fff;border:1px solid var(--line,#dce3eb);border-top:3px solid var(--brand);border-radius:10px;text-align:left}.cp-ask li{position:relative;padding:13px 0 13px 1.7em;border-bottom:1px dashed var(--line,#dce3eb);color:var(--ink)}.cp-ask li:last-child{border-bottom:0}.cp-ask li:before{content:"✓";position:absolute;left:0;color:var(--brand);font-weight:800}'
n=0
for u,(t,items) in A.items():
    f=P/u.strip('/')/'index.html'; s=f.read_text(encoding='utf-8')
    s=re.sub(r'<section class="cp-ask">.*?</section>','',s,flags=re.S); s=re.sub(r'<style id="cp-ask-css">.*?</style>','',s,flags=re.S)
    assert '<section class="cp-end">' in s, u
    box=f'<section class="cp-ask"><h2>{html.escape(t)}</h2><ul>'+''.join(f'<li>{html.escape(x)}</li>' for x in items)+'</ul></section>'
    s=s.replace('<section class="cp-end">',box+'<section class="cp-end">',1).replace('</head>',f'<style id="cp-ask-css">{CSS}</style></head>',1)
    f.write_text(s,encoding='utf-8'); n+=1
print('체크 상자',n,'쪽')
