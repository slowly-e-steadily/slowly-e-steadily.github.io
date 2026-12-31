"""원본 '내사이트' 폴더에서 공개할 것만 골라 이 저장소로 가져옴.
사용: python3 tools/update_from.py <원본 폴더>   (끝나면 python3 tools/build.py 로 확인)
제외: 이탈리아어·간호지침 글, 옛 퀴즈, 점검 캡처, 작업용 도구·경로, 어디에도 안 쓰인 그림.
여기서 자동으로 채워진 blog_url 은 지우지 않음."""
import json, pathlib, re, shutil, sys
SRC = pathlib.Path(sys.argv[1]).resolve(); DST = pathlib.Path(__file__).resolve().parent.parent
SITE_URL = 'https://slowly-e-steadily.github.io'
SKIP = ('italian', 'nursing')
skip = lambda name: any(name.endswith('-' + s) for s in SKIP)
load = lambda p: json.loads(p.read_text(encoding='utf-8'))
assert (SRC/'config.json').exists() and SRC != DST, '원본 폴더를 확인하세요'
old = {p.name: load(p).get('blog_url') for p in (DST/'content'/'posts').glob('*.json')}
for d in ('content', 'static'):
    if (DST/d).exists(): shutil.rmtree(DST/d)
def put(rel, text):
    f = DST/rel; f.parent.mkdir(parents=True, exist_ok=True); f.write_text(text, encoding='utf-8')
imgs = set()
for kind in ('notes', 'posts', 'quiz', 'drugs'):
    for p in sorted((SRC/'content'/kind).glob('*.json')):
        if kind in ('posts', 'quiz') and skip(p.stem): continue
        t = p.read_text(encoding='utf-8'); x = json.loads(t)
        if kind == 'notes' and x['kind'] in SKIP: continue
        if kind == 'posts' and not x.get('blog_url') and old.get(p.name):
            x['blog_url'] = old[p.name]; t = json.dumps(x, ensure_ascii=False, indent=1)
        imgs |= set(re.findall(r'@IMG@/([^"\\]+)', t))
        if isinstance(x, dict) and x.get('thumb'): imgs.add(x['thumb'])
        put(f'content/{kind}/{p.name}', t)
missing = [i for i in sorted(imgs) if not (SRC/'static'/i).exists()]
assert not missing, f'없는 그림: {missing}'
for i in imgs:
    f = DST/'static'/i; f.parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(SRC/'static'/i, f)
c = load(SRC/'config.json'); c.pop('topic_notes', None); c['site_url'] = SITE_URL
put('config.json', json.dumps(c, ensure_ascii=False, indent=1) + '\n')
for t in ('build.py', 'sync_blog.py'): shutil.copyfile(SRC/'tools'/t, DST/'tools'/t)
bad = re.compile(r'/mnt/|/home/user|claude\.ai|cmsg_|notion\.(?:so|site)|(?<![\w.])[\w.+-]+@(?!users\.noreply)[\w-]+\.[a-z]{2,}')
hits = [(str(p.relative_to(DST)), m[0]) for d in ('content', 'config.json') for p in ([DST/d] if (DST/d).is_file() else (DST/d).rglob('*.json')) for m in bad.finditer(p.read_text(encoding='utf-8'))]
assert not hits, f'공개하면 안 되는 내용: {hits[:10]}'
print('그림', len(imgs), '· 노트', len(list((DST/'content/notes').glob('*'))), '· 약', len(list((DST/'content/drugs').glob('*'))))
