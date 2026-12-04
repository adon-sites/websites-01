#!/usr/bin/env python3
"""홈 구조화 데이터에 사이트 이름(WebSite) 노드를 넣는다 — 검색 화면의 사이트 이름용(2026-12-04 사용자 "진행해줘"). 여러 번 돌려도 한 번만 들어간다."""
import json
from pathlib import Path
D = 'brandnewclinicinfo.co.kr'; NAME = '강남소프웨이브 | 브랜뉴의원'
p = Path(__file__).resolve().parent.parent / 'dist' / 'index.html'
h = p.read_text(encoding='utf-8')
if '"@type":"WebSite"' not in h.replace(': ', ':'):
    node = {'@context': 'https://schema.org', '@type': 'WebSite', '@id': f'https://{D}/#website', 'url': f'https://{D}/', 'name': NAME, 'inLanguage': 'ko-KR', 'publisher': {'@id': f'https://{D}/#clinic'}}
    tag = '<script type="application/ld+json">' + json.dumps(node, ensure_ascii=False, separators=(',', ':')) + '</script>'
    assert '</head>' in h
    p.write_text(h.replace('</head>', tag + '</head>', 1), encoding='utf-8'); print('사이트 이름 노드 추가:', NAME)
