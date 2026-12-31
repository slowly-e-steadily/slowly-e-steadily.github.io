"""네이버 블로그 RSS를 읽어 제목이 같은 글의 blog_url을 채움(GitHub Actions에서 매일 실행)."""
import json, pathlib, re, urllib.request, xml.etree.ElementTree as ET
ROOT = pathlib.Path(__file__).resolve().parent.parent
C = json.loads((ROOT/'config.json').read_text(encoding='utf-8'))
norm = lambda s: re.sub(r'[\W_]+', '', s or '').lower()
req = urllib.request.Request(C['blog_rss'], headers={'User-Agent': 'Mozilla/5.0 (study-site rss sync)'})
xml = urllib.request.urlopen(req, timeout=30).read()
items = {}
for it in ET.fromstring(xml).iter('item'):
    t, l = it.findtext('title'), it.findtext('link')
    if t and l: items[norm(t)] = l.split('?')[0]
changed = 0
for f in (ROOT/'content'/'posts').glob('*.json'):
    p = json.loads(f.read_text(encoding='utf-8'))
    if p.get('blog_url'): continue
    k = norm(p['title'])
    hit = items.get(k) or next((v for t, v in items.items() if k and (t.startswith(k[:20]) or k.startswith(t[:20])) and len(t) > 10), None)
    if hit:
        p['blog_url'] = hit; f.write_text(json.dumps(p, ensure_ascii=False, indent=1), encoding='utf-8'); changed += 1
        print('linked', p['slug'], hit)
print('rss items', len(items), 'newly linked', changed)
