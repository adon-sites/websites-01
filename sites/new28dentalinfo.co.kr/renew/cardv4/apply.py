# 홈 카드 v4 적용(정적 사이트): apply.py <public> <spec.json> <카드 사진 폴더>
#  홈 카드 6장의 지금 사진 주소를 순서대로 새 사진(cardv4-k-860.jpg)으로 바꾼다(홈·카드 쪽·ItemList·og 모두), 홈 카드 아래 칸을 둥근 회색 칸 · 제목 두 줄로.
import sys, re, json, shutil
from pathlib import Path
P=Path(sys.argv[1]); spec=json.load(open(sys.argv[2])); O=Path(sys.argv[3])
h=(P/'index.html').read_text(encoding='utf-8')
m=h.find('<main'); old=re.findall(r'<a class="card" href="[^"]+">\s*<img src="(/images/[^"]+-860\.jpg)"',h[m:])[:6]
assert len(old)==6, old
SZ=1180   # 카드 사진 크기(사용자 12-01 21:13 1180×1180 통일)
if spec.get('cards'):
    mp={}
    for o,c in zip(old,spec['cards']):
        f=sorted(O.glob(f'{c["name"]}-*.jpg'))[0]; shutil.copy(f, P/'images'/f.name); mp[o]='/images/'+f.name
else:
    from PIL import Image as _I   # 생성기 빌드(CI)에는 PIL 이 없을 수 있어 여기서만 부른다
    # 공식 배너 카드: 같은 그림을 1180×1180(원본이 작으면 그 크기) 새 파일로
    mp={}
    for o in old:
        base=o.rsplit('/',1)[1].rsplit('-860.jpg',1)[0]; n=f'{base}-c{SZ}.jpg'
        src=next((P/'images'/f'{base}-{w}.{e}' for w in (1200,1080,1000) for e in ('webp','jpg','png') if (P/'images'/f'{base}-{w}.{e}').exists()), P/o.lstrip('/'))   # 큰 원본이 있으면 그것으로
        im=_I.open(src).convert('RGB'); sz=min(SZ,min(im.size)); n=f'{base}-c{sz}.jpg'   # 원본이 작으면 그 크기 그대로
        im.resize((sz,sz),_I.LANCZOS).save(P/'images'/n,quality=90); mp[o]='/images/'+n
n=0
for f in P.rglob('*.html'):
    s=f.read_text(encoding='utf-8'); o=s
    for a,b in mp.items():
        w=re.search(r'-c?(\d+)\.jpg$',b).group(1)
        s=re.sub(r'(src="'+re.escape(b)+r'"[^>]*?)width="860" height="860"',r'\g<1>width="'+w+'" height="'+w+'"',s.replace(a,b))
    m_og=re.search(r'property="og:image" content="([^"]+)"',s)
    if m_og and m_og.group(1) in ['https://'+x for x in []] or (m_og and any(m_og.group(1).endswith(v) for v in mp.values())):
        w=re.search(r'-c?(\d+)\.jpg$',m_og.group(1)).group(1)
        s=re.sub(r'(<meta property="og:image:(?:width|height)" content=")\d+(")',r'\g<1>'+w+r'\2',s)
    if s!=o: f.write_text(s,encoding='utf-8'); n+=1
CSS='<style id="cardv4">#treatments .grid{gap:22px}#treatments .card{border:0!important;border-radius:26px!important;overflow:hidden;background:#f4f4f4!important;box-shadow:none!important}#treatments .card img{border-radius:26px 26px 0 0;display:block}#treatments .card .body{background:#f4f4f4;padding:24px 26px 30px!important}#treatments .card h3{font-size:1.55rem!important;font-weight:500!important;line-height:1.42!important;color:#1d1d1f!important;letter-spacing:-.02em;word-break:keep-all;min-height:2.84em;margin:0}@media(max-width:640px){#treatments .card h3{font-size:1.2rem!important}}</style>'
h=(P/'index.html').read_text(encoding='utf-8')
h=re.sub(r'<style id="cardv4">.*?</style>','',h,flags=re.S).replace('</head>',CSS+'</head>',1)
def br(mm):
    t=mm.group(2)
    if '<br>' in t: return mm.group(0)
    t=t.replace(', ',',<br>',1) if ', ' in t else (t.replace(' ','<br>',1) if ' ' in t else t)
    return mm.group(1)+t+mm.group(3)
i=h.find('<main'); j=h.find('</section>',i)
h=h[:i]+re.sub(r'(<a class="card"[^>]*>\s*<img[^>]*>\s*<div class="body">\s*<h3>)([^<]*)(</h3>)',br,h[i:j])+h[j:]
(P/'index.html').write_text(h,encoding='utf-8'); print('카드 v4: 사진 6장 바꿈 ·',n,'쪽')
