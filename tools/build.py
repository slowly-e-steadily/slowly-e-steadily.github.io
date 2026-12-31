"""content/ + static/ → docs/ (정적 사이트). 사용: python3 tools/build.py"""
import re, json, pathlib, shutil, html, datetime
ROOT = pathlib.Path(__file__).resolve().parent.parent
C = json.loads((ROOT/'config.json').read_text(encoding='utf-8'))
import os
OUT = pathlib.Path(os.environ.get('SITE_OUT', ROOT/'docs'))
CAT = {  # 이름, 진한색, 연한색, 순서
 'italian':('이탈리아어','#1F7A4D','#E3F2EA',0), 'disease':('질병','#17706F','#E0F1F0',1),
 'drug':('약물','#2B4C9B','#E4EAF7',2), 'imaging':('영상 판독','#3B2F63','#EAE6F3',3),
 'lab':('검사','#A4520B','#FBEFE2',4), 'surgery':('수술·시술','#8E2B3A','#F8E8EA',5),
 'nursing':('간호지침','#0A6E91','#E2F2F8',6)}
e = lambda s: html.escape(str(s), quote=True)

posts = [json.loads(p.read_text(encoding='utf-8')) for p in (ROOT/'content'/'posts').glob('*.json')]
posts.sort(key=lambda p: (-p['day'], CAT[p['cat']][3]))
for p in posts:
    qf = ROOT/'content'/'quiz'/f"{p['slug']}.json"
    p['quiz'] = json.loads(qf.read_text(encoding='utf-8')) if qf.exists() else []
CAT['medical']=('의학 노트','#17706F','#E0F1F0',1)
blog = {p['slug']: p for p in posts}
notes = [json.loads(f.read_text(encoding='utf-8')) for f in (ROOT/'content'/'notes').glob('*.json')]
URLS = C.get('url_slugs', {})                      # 일차 → 주소(질병 이름). 화면·주소에는 일차를 쓰지 않음
for n in notes:
    n['cat'] = n['kind']
    n['src'] = n['slug']
    if n['day']: n['slug'] = URLS.get(str(n['day']), n['slug'])
    n['quiz'] = [dict(q, c=CAT[c][0], p=n['slug'], d=n['day']) for c in n['cats'] for q in blog.get(f"d{n['day']}-{c}", {}).get('quiz', [])]
    n['blogs'] = [blog[f"d{n['day']}-{c}"] for c in n['cats'] if f"d{n['day']}-{c}" in blog]
    n['thumb'] = n['blogs'][0]['thumb'] if n['blogs'] else None
    if len(n['blogs']) == 1: n['title'] = n['blogs'][0]['title']  # 검색어가 앞에 오는 블로그 제목을 노트 제목으로
def noday(t):                                     # 화면에는 일차를 쓰지 않음: 본문·퀴즈 속 'n일차' 표현 정리
    if not isinstance(t, str) or '일차' not in t: return t
    t = re.sub(r'^\(\d+일차[^)]*\)\s*', '', t)
    t = re.sub(r',?\s*\d+일차 (?:간호지침|이탈리아어)[^)<]*', '', t)
    t = re.sub(r'\s*[—–]\s*\d+일차', '', t)
    t = re.sub(r'(\d+일차 [^)<]*?)\s*연결\)', r'\1)', t)
    t = re.sub(r'\s*\(\d+일차\)', '', t)
    t = re.sub(r'\d+일차!?\s*', '', t)
    t = re.sub(r'\(\s*연결\s*\)|\(\s*\)', '', t)
    return t
def _nd(x):
    if isinstance(x, dict): return {k: _nd(v) for k, v in x.items()}
    if isinstance(x, list): return [_nd(v) for v in x]
    return noday(x)
for n in notes:
    for k in ('html', 'title', 'desc'): n[k] = noday(n.get(k))
    n['quiz'] = _nd(n['quiz']); n['blogs'] = [dict(b, title=noday(b['title'])) for b in n['blogs']]
FIELDS = C.get('fields', {})                       # 일차 → 분야
FORDER = C.get('field_order', [])
for n in notes:
    n.setdefault('field', FIELDS.get(str(n['day']), '기타'))
    if not n['day']:                                  # 사이트 전용(일차 없는) 노트
        qf = ROOT/'content'/'quiz'/f"{n['src']}.json"
        n['quiz'] = [_nd(dict(q, c=CAT[n['kind']][0], p=n['slug'], d=0)) for q in (json.loads(qf.read_text(encoding='utf-8')) if qf.exists() else [])]
        n['thumb'] = n.get('thumb')
FO = lambda f: FORDER.index(f) if f in FORDER else len(FORDER)
notes.sort(key=lambda n: (-n['day'] if n['day'] else 1, FO(n['field']), CAT[n['kind']][3]))
days = sorted({n['day'] for n in notes if n['day']}, reverse=True)
DRUGS = [json.loads(f.read_text(encoding='utf-8')) for f in (ROOT/'content'/'drugs').glob('*.json')] if (ROOT/'content'/'drugs').exists() else []
DRUGS.sort(key=lambda d: (d['cls'], d['name']))
def _txt(h): return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', h)))
for n in notes: n['drugs'] = []
for d in DRUGS:                                   # 약 ↔ 노트 연결: 머리말 notes 또는 본문에 이름·상품명이 나오면
    keys = [k for k in [d['name']] + d['brands'] + d['aliases'] if len(k) >= 2]
    d['rel'] = []
    for n in notes:
        tag_hit = any((t == f"d{n['day']}" and n['day']) or (not n['day'] and t in n['title']) for t in d['notes'])
        if tag_hit or any(k in _txt(n['html']) or k in n['title'] for k in keys):
            d['rel'].append(n); n['drugs'].append(d)

CSS = """
:root{--ink:#1d2321;--sub:#5b6662;--bg:#fbfaf7;--card:#fff;--line:#e6e3dc;--acc:#1F7A4D;--r:16px}
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--ink);font:17px/1.75 "Pretendard","Apple SD Gothic Neo","Noto Sans KR","Malgun Gothic",system-ui,sans-serif;word-break:keep-all;overflow-wrap:anywhere}
a{color:inherit}img{max-width:100%;display:block}
.w{max-width:1080px;margin:0 auto;padding:0 20px}.n{max-width:740px;margin:0 auto;padding:0 20px}
.top{border-bottom:1px solid var(--line);background:#fff;position:sticky;top:0;z-index:5}
.top .w{display:flex;align-items:center;gap:20px;height:60px}
.logo{font-weight:800;text-decoration:none;font-size:18px;letter-spacing:-.02em}.logo span{color:var(--acc)}
.top nav{margin-left:auto;display:flex;gap:18px;font-size:15px}.top nav a{text-decoration:none;color:var(--sub)}.top nav a:hover{color:var(--ink)}
.hero{padding:56px 0 28px}.hero h1{font-size:clamp(28px,5vw,44px);line-height:1.25;margin:0 0 12px;letter-spacing:-.03em}
.hero p{color:var(--sub);margin:0;max-width:640px}
.cta{display:inline-flex;align-items:center;gap:8px;margin-top:22px;background:var(--acc);color:#fff;text-decoration:none;font-weight:700;padding:12px 20px;border-radius:999px}
.chips{display:flex;flex-wrap:wrap;gap:8px;margin:28px 0 8px}
.chip{border:1px solid var(--line);background:#fff;border-radius:999px;padding:6px 14px;font:inherit;font-size:14px;cursor:pointer;color:var(--sub);text-decoration:none}
.chip.on{background:var(--ink);color:#fff;border-color:var(--ink)}
.day{margin:36px 0}.day h2{font-size:20px;margin:0 0 14px;display:flex;align-items:baseline;gap:10px}.day h2 small{color:var(--sub);font-weight:400;font-size:14px}
.day h2 a{margin-left:auto;font-size:14px;font-weight:600;color:var(--acc);text-decoration:none}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:16px}
.card{background:var(--card);border:1px solid var(--line);border-radius:var(--r);overflow:hidden;text-decoration:none;display:flex;flex-direction:column;transition:transform .15s,box-shadow .15s}
.card:hover{transform:translateY(-2px);box-shadow:0 8px 24px rgba(0,0,0,.07)}
.card img{aspect-ratio:1;object-fit:cover;width:100%}
.card div{padding:12px 14px 16px}.card b{display:block;font-size:15.5px;line-height:1.45}
.tag{display:inline-block;font-size:12px;font-weight:700;padding:2px 9px;border-radius:999px;margin-bottom:6px}
.qn{font-size:12.5px;color:var(--sub);margin-top:6px}
article{padding:36px 0 20px}article h1{font-size:clamp(24px,4.4vw,34px);line-height:1.35;letter-spacing:-.02em;margin:8px 0 10px}
.meta{color:var(--sub);font-size:14px}.thumb{border-radius:var(--r);margin:22px 0;border:1px solid var(--line);max-width:420px}
.lead{font-size:18px}.box{background:#fff;border:1px solid var(--line);border-radius:var(--r);padding:18px 22px;margin:24px 0}
.box h2{font-size:17px;margin:0 0 8px}.box ol{margin:0;padding-left:22px}.box li{margin:3px 0}
table{border-collapse:collapse;width:100%;font-size:15px;margin:6px 0;background:#fff}th,td{border:1px solid var(--line);padding:8px 10px;text-align:left;vertical-align:top}th{background:#f3f1ec}
.tw{overflow-x:auto}
.blog{display:flex;gap:14px;align-items:center;justify-content:space-between;flex-wrap:wrap;background:#03c75a;color:#fff;border-radius:var(--r);padding:18px 22px;margin:28px 0;text-decoration:none}
.blog b{font-size:17px}.blog span{background:#fff;color:#03a14a;font-weight:800;border-radius:999px;padding:8px 16px;font-size:15px}
.quiz h2{font-size:22px;margin:40px 0 4px}.quiz>p{color:var(--sub);margin:0 0 12px;font-size:15px}
.q{background:#fff;border:1px solid var(--line);border-radius:var(--r);padding:18px 20px;margin:14px 0}
.q .t{font-weight:700;margin:0 0 10px}.q .k{font-size:13px;color:var(--sub);font-weight:700}
.q button{display:block;width:100%;text-align:left;font:inherit;font-size:16px;padding:10px 14px;margin:7px 0;border:1.5px solid var(--line);border-radius:12px;background:#faf9f6;color:var(--ink);cursor:pointer}
.q button:hover:not(:disabled){border-color:#bbb}.q button:disabled{cursor:default}
.q button.ok{border-color:#1F7A4D;background:#e3f2ea;font-weight:700}.q button.no{border-color:#c8323c;background:#fbe4e6}
.q .x{display:none;margin-top:8px;font-size:15px;background:#f6f4ef;border-radius:10px;padding:10px 12px}.q.d .x{display:block}
.score{position:sticky;bottom:12px;background:var(--ink);color:#fff;border-radius:999px;padding:10px 18px;font-size:15px;width:max-content;margin:18px auto;box-shadow:0 6px 20px rgba(0,0,0,.2)}
.fin{display:none;text-align:center;background:var(--acc);color:#fff;border-radius:var(--r);padding:24px;margin:20px 0}.fin b{font-size:28px;display:block}
.fin button{margin-top:10px;font:inherit;font-weight:700;border:0;border-radius:999px;padding:8px 18px;cursor:pointer}
.pn{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin:30px 0}.pn a{background:#fff;border:1px solid var(--line);border-radius:12px;padding:12px 14px;text-decoration:none;font-size:14.5px}.pn small{display:block;color:var(--sub)}
.md h2{font-size:23px;margin:38px 0 10px;letter-spacing:-.02em}.md h3{font-size:19px;margin:28px 0 8px}.md img{border-radius:12px;border:1px solid var(--line);margin:14px auto}.md blockquote{margin:16px 0;padding:12px 16px;background:#fff;border-left:4px solid var(--acc);border-radius:8px}.md hr{border:0;border-top:1px solid var(--line);margin:30px 0}.md code{background:#f1efe9;padding:1px 5px;border-radius:5px}.md li{margin:3px 0}
.dd{position:relative}#ddb{display:inline-flex;align-items:center;gap:8px;font:inherit;font-size:15px;font-weight:700;border:1px solid var(--line);background:#fff;border-radius:999px;padding:9px 16px;min-height:44px;cursor:pointer;color:var(--ink)}#ddb span{font-weight:400;color:var(--sub)}#ddb:focus-visible,.menu button:focus-visible{outline:3px solid var(--acc);outline-offset:2px}.menu{position:absolute;top:calc(100% + 6px);left:0;z-index:10;background:#fff;border:1px solid var(--line);border-radius:14px;box-shadow:0 12px 32px rgba(0,0,0,.14);padding:6px;min-width:210px}.menu p{margin:8px 12px 2px;font-size:12.5px;color:var(--sub);font-weight:700}.menu button{display:flex;align-items:center;width:100%;text-align:left;font:inherit;font-size:15px;border:0;background:none;border-radius:10px;padding:10px 12px;min-height:44px;cursor:pointer;color:var(--ink)}.menu button:hover{background:#f3f1ec}.menu button.on{font-weight:700}.menu button.on::after{content:'✓';margin-left:auto;color:var(--acc)}
.ctl{display:flex;flex-wrap:wrap;gap:10px;margin:22px 0 0}.seg{display:inline-flex;border:1px solid var(--line);border-radius:999px;background:#fff;padding:3px}.seg button{font:inherit;font-size:14.5px;border:0;background:none;border-radius:999px;padding:8px 16px;cursor:pointer;color:var(--sub);min-height:40px}.seg button.on{background:var(--ink);color:#fff;font-weight:700}.cta.ghost{background:#fff;color:var(--acc);border:1.5px solid var(--acc);margin-left:6px}.pn.sub{margin-top:-18px}.pn.sub a{background:transparent}
.wn-count{display:inline-block;min-width:18px;height:18px;line-height:18px;border-radius:9px;background:#c8323c;color:#fff;font-size:11px;font-weight:700;text-align:center;margin-left:4px;padding:0 5px;vertical-align:1px}.q .k a{color:var(--acc)}
.ph{aspect-ratio:1;color:#fff;padding:16px;display:flex;flex-direction:column;justify-content:flex-end}.ph span{font-size:13px;opacity:.85}.ph b{font-size:20px;line-height:1.3}
.gl{margin:8px 0 0;font-size:14.5px;color:var(--sub)}.gl summary{cursor:pointer;font-weight:700;color:var(--acc);padding:6px 0;min-height:36px}.gl ul,.gla ul{margin:4px 0 0;padding-left:18px}.gl li,.gla li{margin:3px 0}.gla{margin-top:8px;font-size:14.5px}.q.d .gl{display:none}
.lv{display:inline-block;font-size:11.5px;padding:0 7px;border-radius:999px;background:#E3F2EA;color:#1F7A4D}.lv.a{background:#FBE4E6;color:#a3262f}.lvsel{margin:6px 0 4px}
.why{margin:8px 0 0;padding-left:18px}.why li{margin:4px 0}.why b{color:#c8323c;font-size:14px}
.guide{position:relative;background:#fff;border:1.5px solid var(--acc);border-radius:var(--r);padding:16px 20px;margin:18px 0}.guide h2{font-size:17px;margin:0 0 8px}.guide ol{margin:0;padding-left:22px}.guide li{margin:4px 0}.guide .gx{position:absolute;top:8px;right:8px;border:0;background:none;font:inherit;font-size:20px;cursor:pointer;color:var(--sub);min-width:40px;min-height:40px}
.srch{width:100%;font:inherit;font-size:16px;padding:12px 16px;border:1.5px solid var(--line);border-radius:999px;background:#fff;margin:14px 0 0}.srch:focus{outline:none;border-color:var(--acc)}#sr{margin:12px 0}#sr a{display:block;background:#fff;border:1px solid var(--line);border-radius:12px;padding:12px 14px;margin:8px 0;text-decoration:none;color:var(--ink)}#sr a b{display:block}#sr small{color:var(--sub);font-size:13.5px}#sr mark{background:#fff2a8}#sr p{color:var(--sub)}
.drow{display:block;background:#fff;border:1px solid var(--line);border-radius:12px;padding:12px 14px;margin:8px 0;text-decoration:none}.drow span{color:var(--sub);font-size:14px}.drow small{display:block;color:var(--sub);font-size:13.5px}
.dbox a.chip{display:inline-flex;gap:6px;align-items:baseline;margin:4px 6px 4px 0;text-decoration:none}.dbox small{color:var(--sub);font-size:12px}
.note{font-size:13.5px;color:var(--sub);border-top:1px solid var(--line);margin-top:30px;padding-top:14px}
.ad{margin:24px 0;min-height:0}
footer{border-top:1px solid var(--line);margin-top:50px;padding:28px 0 40px;font-size:13.5px;color:var(--sub)}footer a{margin-right:14px}
.side,.rdbtn{display:none}.side h2,.sheet h2{font-size:15px;margin:0 0 8px}.side ol,.sheet ol{list-style:none;margin:0;padding:0}
.side a,.sheet a{display:block;text-decoration:none;color:var(--sub);font-size:14px;line-height:1.5;padding:6px 10px;border-left:3px solid var(--line)}.side a:hover{color:var(--ink);background:#f3f1ec}.side a:focus-visible,.sheet a:focus-visible,.rdbtn:focus-visible{outline:3px solid var(--acc);outline-offset:-2px}
.side a.on,.sheet a.on{color:var(--acc);border-left-color:var(--acc);font-weight:700}.side a small,.sheet a small{display:block;font-size:12px;color:var(--sub);font-weight:400}
.side h2{font-size:12.5px;color:#6f7774;font-weight:600;padding-left:10px}.side a{font-size:13px;color:#6f7774;padding:4px 10px;border-left-color:transparent}.side a small{display:none}.side a.on{border-left-color:var(--acc);font-weight:600}
@media(min-width:1200px){main.read{display:grid;grid-template-columns:minmax(0,250px) minmax(0,700px) minmax(0,250px);justify-content:center;gap:32px;max-width:none}.side{display:block}.side>div{position:sticky;top:76px;max-height:min(640px,calc(100vh - 96px));overflow-y:auto;overscroll-behavior:contain;padding:36px 4px 8px 0;scrollbar-width:none}.side>div::-webkit-scrollbar{display:none}main.read .toc,main.read nav.dbox{display:none}}
@media(max-width:1199px){.rdbtn.show{display:block;position:fixed;right:14px;bottom:72px;z-index:6;font:inherit;font-size:15px;font-weight:700;border:0;border-radius:999px;background:var(--acc);color:#fff;padding:10px 18px;min-height:44px;box-shadow:0 6px 20px rgba(0,0,0,.25);cursor:pointer}}
.sheet{border:0;padding:0;margin:auto auto 0;width:100%;max-width:560px;max-height:75vh;border-radius:18px 18px 0 0;background:var(--card);color:var(--ink)}.sheet::backdrop{background:rgba(0,0,0,.4)}.sheet[open]{display:flex;flex-direction:column}.sheet .sb{overflow-y:auto;padding:4px 20px 24px}.sheet .sh{display:flex;gap:8px;padding:14px 16px 10px;border-bottom:1px solid var(--line)}.sheet .sh button{font:inherit;font-size:15px;min-height:44px;padding:0 14px;border:0;background:none;border-radius:999px;color:var(--sub);cursor:pointer}.sheet .sh button.on{background:var(--ink);color:#fff;font-weight:700}.sheet .sh .sx{margin-left:auto}.sheet .sb a{padding:10px 12px;font-size:15.5px}.sheet .sb h2{display:none}.sheet .sb>div{padding-top:10px}
.logo,.top nav a{white-space:nowrap}.rd{font-size:14px;color:var(--sub);margin:4px 0 0}.toc ol{columns:1}.toc a{text-decoration:none;color:var(--acc)}.qjump{margin:14px 0 0}.qjump .cta{margin-top:0;font-size:15px;padding:10px 18px}html{scroll-behavior:smooth;scroll-padding-top:72px}
@media(max-width:600px){body{font-size:16px}.top .w{gap:10px}.logo{font-size:16px}.top nav{gap:12px;font-size:14px}.pn{grid-template-columns:1fr}
.grid{grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}.card div{padding:9px 10px 12px}.card b{font-size:14px;line-height:1.4}.tag{font-size:11px;padding:1px 7px}.qn{font-size:12px}
.hero{padding:36px 0 18px}.cta{padding:11px 16px;font-size:15px}.cta.ghost{margin-left:0;margin-top:10px}}
@media(max-width:600px){.top nav .nx{display:none}}.logo i{font-style:normal}@media(max-width:440px){.logo .lx{display:none}.top nav{gap:11px;font-size:14px}}@media(max-width:380px){.logo{font-size:15px}.top nav{gap:10px;font-size:13.5px}}
"""

QUIZJS = """
var WN={get:function(){try{return JSON.parse(localStorage.getItem('wrongNote')||'{}')}catch(x){return {}}},set:function(o){try{localStorage.setItem('wrongNote',JSON.stringify(o))}catch(x){}},
 id:function(s){var h=0;for(var i=0;i<s.length;i++)h=(h*31+s.charCodeAt(i))|0;return 'q'+(h>>>0).toString(36)},
 add:function(q){var o=WN.get(),k=WN.id(q.q),r=o[k]||{q:q.q,o:q.o,a:q.a,e:q.e,w:q.w,g:q.g,c:q.c||'기타',p:q.p||'',d:q.d||0,n:0};r.n++;r.at=Date.now();o[k]=r;WN.set(o);WN.badge()},
 del:function(q){var o=WN.get(),k=WN.id(q.q);if(o[k]){delete o[k];WN.set(o);WN.badge()}},
 badge:function(){var n=Object.keys(WN.get()).length;document.querySelectorAll('.wn-count').forEach(function(b){b.textContent=n?n:'';b.style.display=n?'':'none'})}};
function ADV(q){return (q.g||[]).some(function(x){return !x.after})}
function LV(q){return ADV(q)?'<span class="lv a">심화</span>':'<span class="lv">기본</span>'}
function SHUF(q){var p=q.o.map(function(_,i){return i});for(var i=p.length-1;i>0;i--){var j=Math.floor(Math.random()*(i+1)),x=p[i];p[i]=p[j];p[j]=x}var c={};for(var k in q)c[k]=q[k];c.o=p.map(function(i){return q.o[i]});c.a=p.indexOf(q.a);if(q.w)c.w=p.map(function(i){return q.w[i]||''});return c}
function GL(q,esc){var g=(q.g||[]).filter(function(x){return !x.after});return g.length?'<details class="gl"><summary>용어 뜻 보기</summary><ul>'+g.map(function(x){return '<li><b>'+esc(x.t)+'</b> '+esc(x.d)+'</li>'}).join('')+'</ul></details>':''}
function XP(q,esc){var h='<b>해설</b> '+esc(q.e);if(q.w&&q.w.some(function(x){return x})){h+='<ul class="why">'+q.o.map(function(o,j){return j===q.a||!q.w[j]?'':'<li><b>'+'ABCDE'[j]+'가 틀린 이유</b> '+esc(q.w[j])+'</li>'}).join('')+'</ul>'}var ga=q.g||[];if(ga.length)h+='<div class="gla"><b>용어 정리</b><ul>'+ga.map(function(x){return '<li><b>'+esc(x.t)+'</b> '+esc(x.d)+'</li>'}).join('')+'</ul></div>';return h}
WN.badge();
document.querySelectorAll('.quiz').forEach(function(Z){
 var S0=Z.querySelector('script[type="application/json"]');if(!S0)return;var ALL0=JSON.parse(S0.textContent),ALL=ALL0,PER=10,R=0,RN=Math.ceil(ALL.length/PER),Q=[],L=Z.querySelector('.qs'),S=Z.querySelector('.score'),F=Z.querySelector('.fin'),FB=F.querySelector('button'),n=0,r=0;
 function esc(s){return String(s).replace(/[&<>"]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})}
 function draw(){n=0;r=0;Q=ALL.slice(R*PER,R*PER+PER).map(SHUF);
  L.innerHTML=(RN>1?'<p class="rd">'+(R+1)+'번째 묶음 · 전체 '+ALL.length+'문제 중 '+(R*PER+1)+'~'+(R*PER+Q.length)+'번</p>':'')+Q.map(function(q,i){return '<div class="q"><div class="k">Q'+(R*PER+i+1)+(q.c?' · '+esc(q.c):'')+''+' · '+LV(q)+'</div><p class="t">'+esc(q.q)+'</p>'+q.o.map(function(o,j){return '<button data-i="'+i+'" data-j="'+j+'">'+'ABCDE'[j]+'. '+esc(o)+'</button>'}).join('')+GL(q,esc)+'<div class="x">'+XP(q,esc)+'</div></div>'}).join('');F.style.display='none';up()}
 function up(){S.textContent='푼 문제 '+n+' / '+Q.length+' · 맞힌 문제 '+r}
 L.addEventListener('click',function(ev){var b=ev.target.closest('button');if(!b)return;var i=+b.dataset.i,j=+b.dataset.j,q=Q[i],box=b.parentNode;
  box.querySelectorAll('button').forEach(function(x){x.disabled=true;if(+x.dataset.j===q.a)x.classList.add('ok')});
  if(j!==q.a){b.classList.add('no');WN.add(q)}else{r++;WN.del(q)}n++;box.classList.add('d');up();
  if(n===Q.length){var last=R+1>=RN;F.style.display='block';F.querySelector('b').textContent=r+' / '+Q.length;F.querySelector('i').textContent=(r===Q.length?'전부 맞혔어요!':(r/Q.length>=.7?'잘했어요. 틀린 문제는 오답노트에 모였어요.':'틀린 문제는 오답노트에 모였어요. 해설을 읽고 다시 풀어 봐요.'));FB.textContent=last?(RN>1?'처음 묶음부터 다시':'다시 풀기'):'다음 10문제 풀기'}});
 FB.addEventListener('click',function(){R=R+1>=RN?0:R+1;draw();Z.scrollIntoView({behavior:'smooth'})});
 var nb=ALL0.filter(function(q){return !ADV(q)}).length,na=ALL0.length-nb;if(nb&&na){var sg=document.createElement('div');sg.className='seg lvsel';sg.innerHTML=[['all','전체 '+ALL0.length],['b','기본 '+nb],['a','심화 '+na]].map(function(x,i){return '<button data-l="'+x[0]+'"'+(i?'':' class="on"')+'>'+x[1]+'</button>'}).join('');Z.insertBefore(sg,L);sg.addEventListener('click',function(ev){var b=ev.target.closest('button');if(!b)return;sg.querySelectorAll('button').forEach(function(x){x.classList.toggle('on',x===b)});var l=b.dataset.l;ALL=ALL0.filter(function(q){return l==='all'||(l==='a')===ADV(q)});R=0;RN=Math.ceil(ALL.length/PER);draw()})}
 draw();});
(function(){var I=document.getElementById('dq');if(!I)return;var R=[].slice.call(document.querySelectorAll('.drow')),S=[].slice.call(document.querySelectorAll('.dcls')),cur='all';
function f(){var v=I.value.trim().toLowerCase(),any=0;R.forEach(function(r){var ok=(!v||r.dataset.s.indexOf(v)>=0)&&(cur==='all'||r.parentNode.dataset.g===cur);r.style.display=ok?'':'none';if(ok)any=1});S.forEach(function(s){s.style.display=[].some.call(s.querySelectorAll('.drow'),function(r){return r.style.display!=='none'})?'':'none'});document.getElementById('dn').hidden=!!any}
I.addEventListener('input',f);document.querySelectorAll('.chips .chip').forEach(function(b){b.addEventListener('click',function(){cur=b.dataset.c;document.querySelectorAll('.chips .chip').forEach(function(x){x.classList.toggle('on',x===b)});f()})})})();
(function(){var G=document.getElementById('guide');if(G){try{if(localStorage.getItem('guideHidden'))G.remove();else G.querySelector('.gx').onclick=function(){G.remove();localStorage.setItem('guideHidden','1')}}catch(x){}}
var I=document.getElementById('q'),O=document.getElementById('sr'),LL=document.getElementById('list');if(!I)return;var D=null,T;
function esc(s){return String(s).replace(/[&<>"]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})}
function load(cb){if(D)return cb();fetch('search.json').then(function(r){return r.json()}).then(function(j){D=j;cb()}).catch(function(){O.innerHTML='<p>검색을 불러오지 못했어요.</p>'})}
function hl(t,ws){var h=esc(t);ws.forEach(function(w){h=h.split(esc(w)).join('<mark>'+esc(w)+'</mark>')});return h}
function run(){var v=I.value.trim().toLowerCase();var hide=document.querySelectorAll('#list,.chips,.ctl');if(!v){O.innerHTML='';hide.forEach(function(e){e.style.display=''});return}
 load(function(){var ws=v.split(/\\s+/),res=[];D.forEach(function(d){var tl=d.t.toLowerCase(),xl=d.x.toLowerCase(),sc=0;for(var i=0;i<ws.length;i++){var w=ws[i],a=tl.indexOf(w)>=0,b=xl.indexOf(w)>=0;if(!a&&!b)return;sc+=a?10:1}var p=xl.indexOf(ws[0]),sn=p<0?d.x.slice(0,90):(p>40?'…':'')+d.x.slice(Math.max(0,p-40),p+70)+'…';res.push({d:d,sc:sc,sn:sn})});
 res.sort(function(a,b){return b.sc-a.sc});hide.forEach(function(e){e.style.display='none'});
 O.innerHTML='<p>\u201c'+esc(I.value.trim())+'\u201d 검색 결과 '+res.length+'개</p>'+res.slice(0,30).map(function(r){return '<a href="'+r.d.u+'"><b>'+hl(r.d.t,ws)+'</b><small>'+esc(r.d.m)+'</small><br><small>'+hl(r.sn,ws)+'</small></a>'}).join('')})}
I.addEventListener('input',function(){clearTimeout(T);T=setTimeout(run,200)});I.addEventListener('focus',function(){load(function(){})});})();
(function(){var L=document.getElementById('list'),M=document.getElementById('meta');if(!L||!M)return;M=JSON.parse(M.textContent);
var C=[].slice.call(L.querySelectorAll('.card')),st={v:'day',s:'new',c:'all'};try{Object.assign(st,JSON.parse(localStorage.getItem(M.key||'homeView')||'{}'))}catch(x){}
function el(h){var d=document.createElement('div');d.innerHTML=h;return d.firstChild}
function esc(s){return String(s).replace(/[&<>"]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})}
function draw(){st.v='field';var asc=st.s==='old',cs=C.filter(function(k){return st.c==='all'||k.dataset.c.split(' ').indexOf(st.c)>=0});
 cs.sort(function(a,b){var x=+a.dataset.day,y=+b.dataset.day;if(!x!==!y)return x?-1:1;return (asc?1:-1)*(x-y)||(a.dataset.o-b.dataset.o)});
 var g={},order=[];cs.forEach(function(k){var key=st.v==='day'?k.dataset.day:st.v==='field'?k.dataset.f:k.dataset.c;if(!g[key]){g[key]=[];order.push(key)}g[key].push(k)});
 if(st.v==='cat')order.sort(function(a,b){return M.cats[a][1]-M.cats[b][1]});
 if(st.v==='field')order.sort(function(a,b){var i=M.fields.indexOf(a),j=M.fields.indexOf(b);return (i<0?99:i)-(j<0?99:j)});
 L.innerHTML='';order.forEach(function(key){var h=esc(key)+' <small>'+g[key].length+'편</small>';
  var sec=el('<section class="day"><h2>'+h+'</h2><div class="grid"></div></section>');g[key].forEach(function(k){sec.lastChild.appendChild(k)});L.appendChild(sec)});
 document.querySelectorAll('#ddm button').forEach(function(b){b.classList.toggle('on',st[b.dataset.k]===b.dataset.x)});
 document.getElementById('ddl').textContent='· '+(st.s==='new'?'최신순':'오래된순');
 document.querySelectorAll('.chips .chip').forEach(function(b){b.classList.toggle('on',b.dataset.c===st.c)});
 try{localStorage.setItem(M.key||'homeView',JSON.stringify(st))}catch(x){}}
function bind(sel,key,attr){document.querySelectorAll(sel).forEach(function(b){b.addEventListener('click',function(){st[key]=b.dataset[attr];draw()})})}
bind('.chips .chip','c','c');
var B=document.getElementById('ddb'),N=document.getElementById('ddm');
function open(o){N.hidden=!o;B.setAttribute('aria-expanded',o)}
B.addEventListener('click',function(ev){ev.stopPropagation();open(N.hidden)});
N.addEventListener('click',function(ev){var b=ev.target.closest('button');if(!b)return;st[b.dataset.k]=b.dataset.x;draw();open(false)});
document.addEventListener('click',function(ev){if(!N.contains(ev.target))open(false)});
document.addEventListener('keydown',function(ev){if(ev.key==='Escape'){open(false);B.focus()}});draw();})();

(function(){var W=document.getElementById('wrongapp');if(!W)return;var cur='all';
function esc(s){return String(s).replace(/[&<>"]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})}
function draw(){var o=WN.get(),all=Object.keys(o).map(function(k){return o[k]}).sort(function(a,b){return b.at-a.at});
 var cats={};all.forEach(function(q){cats[q.c]=(cats[q.c]||0)+1});
 if(cur!=='all'&&!cats[cur])cur='all';
 var chips='<div class="chips"><button class="chip'+(cur==='all'?' on':'')+'" data-c="all">전체 '+all.length+'</button>'+Object.keys(cats).map(function(c){return '<button class="chip'+(cur===c?' on':'')+'" data-c="'+esc(c)+'">'+esc(c)+' '+cats[c]+'</button>'}).join('')+'</div>';
 var qs=all.filter(function(q){return cur==='all'||q.c===cur}).map(SHUF);
 if(!all.length){W.innerHTML='<div class="box"><h2>오답노트가 비어 있어요</h2><p>공부노트나 질병별 퀴즈에서 틀린 문제가 여기에 자동으로 모여요. 다시 풀어서 맞히면 노트에서 빠져요.</p><p><a href="quiz/index.html">퀴즈 풀러 가기 →</a></p></div>';return}
 W.innerHTML=chips+'<section class="quiz" data-wrong="1"><h2>'+(cur==='all'?'전체':esc(cur))+' 오답 '+qs.length+'문제</h2><p>다시 풀어서 맞히면 오답노트에서 빠져요. 틀리면 그대로 남아요.</p><div class="qs"></div><div class="score"></div><div class="fin"><b></b><i></i><br><button>오답노트 새로 보기</button></div></section>';
 var Z=W.querySelector('.quiz'),L=Z.querySelector('.qs'),S=Z.querySelector('.score'),F=Z.querySelector('.fin'),n=0,r=0;
 L.innerHTML=qs.map(function(q,i){return '<div class="q"><div class="k">'+LV(q)+' '+esc(q.c)+''+' · 틀린 횟수 '+q.n+(q.p?' · <a href="p/'+esc(q.p)+'.html">노트 보기</a>':'')+'</div><p class="t">'+esc(q.q)+'</p>'+q.o.map(function(o,j){return '<button data-i="'+i+'" data-j="'+j+'">'+'ABCDE'[j]+'. '+esc(o)+'</button>'}).join('')+GL(q,esc)+'<div class="x">'+XP(q,esc)+'</div></div>'}).join('');
 function up(){S.textContent='푼 문제 '+n+' / '+qs.length+' · 맞힌 문제 '+r}up();
 L.addEventListener('click',function(ev){var b=ev.target.closest('button');if(!b)return;var i=+b.dataset.i,j=+b.dataset.j,q=qs[i],box=b.parentNode;
  box.querySelectorAll('button').forEach(function(x){x.disabled=true;if(+x.dataset.j===q.a)x.classList.add('ok')});
  if(j!==q.a){b.classList.add('no');WN.add(q)}else{r++;WN.del(q);box.querySelector('.x').insertAdjacentHTML('afterbegin','<b>맞혔어요! 오답노트에서 뺐어요.</b><br>')}
  n++;box.classList.add('d');up();if(n===qs.length){F.style.display='block';F.querySelector('b').textContent=r+' / '+qs.length;F.querySelector('i').textContent=r===qs.length?'이 주제 오답을 모두 정리했어요!':'남은 문제는 오답노트에 그대로 있어요.'}});
 F.querySelector('button').addEventListener('click',draw);
 W.querySelectorAll('.chips .chip').forEach(function(b){b.addEventListener('click',function(){cur=b.dataset.c;draw()})});}
draw();})();

(function(){var M=document.querySelector('main.read');if(!M)return;var T=M.querySelector('.toc'),D=M.querySelector('nav.dbox'),A=M.querySelector('article');if(!T&&!D)return;
function part(src,ti){var d=document.createElement('div');if(!src)return d;d.innerHTML='<h2>'+ti+'</h2><ol></ol>';src.querySelectorAll('a').forEach(function(a){var li=document.createElement('li'),c=a.cloneNode(true);c.className='';var m=/^(\\d+\\. [^:]{1,14}): /.exec(c.textContent);if(m){c.title=c.textContent;c.textContent=m[1]}li.appendChild(c);d.lastChild.appendChild(li)});return d}
function side(src,ti){var s=document.createElement('aside');s.className='side';s.setAttribute('aria-label',ti);s.appendChild(part(src,ti));return s}
M.insertBefore(side(T,'차례'),A);M.appendChild(side(D,'나오는 약'));
var B=document.createElement('button'),S=document.createElement('dialog');B.className='rdbtn';B.type='button';B.textContent=T&&D?'차례·약':T?'차례':'약';S.className='sheet';S.setAttribute('aria-label',B.textContent);
var ps=[[T,'차례'],[D,'나오는 약']].filter(function(x){return x[0]}).map(function(x){return [x[1],part(x[0],x[1])]});
var h=document.createElement('div'),b=document.createElement('div');h.className='sh';b.className='sb';
function tab(i){ps.forEach(function(p,k){p[1].hidden=k!==i;p[2].classList.toggle('on',k===i);p[2].setAttribute('aria-pressed',k===i)});b.scrollTop=0}
ps.forEach(function(p,i){var t=document.createElement('button');t.type='button';t.textContent=p[0];t.onclick=function(){tab(i)};p[2]=t;h.appendChild(t);b.appendChild(p[1])});
var x=document.createElement('button');x.type='button';x.className='sx';x.textContent='닫기';x.onclick=function(){S.close()};h.appendChild(x);S.appendChild(h);S.appendChild(b);document.body.appendChild(B);document.body.appendChild(S);tab(0);
B.onclick=function(){S.showModal()};S.addEventListener('click',function(ev){if(ev.target===S||ev.target.closest('a'))S.close()});
var H=[].slice.call(M.querySelectorAll('.md h2[id]')),cur=null,tick=0;
function upd(){tick=0;var on=null;H.forEach(function(e){if(e.getBoundingClientRect().top<130)on=e.id});
B.classList.toggle('show',(T||D).getBoundingClientRect().bottom<60);if(on===cur)return;cur=on;
document.querySelectorAll('.side a,.sheet a').forEach(function(a){var y=a.getAttribute('href')==='#'+on;a.classList.toggle('on',y);if(y)a.setAttribute('aria-current','true');else a.removeAttribute('aria-current')});
var a=M.querySelector('.side a.on');if(a&&a.offsetParent){var w=a.closest('.side').firstChild,r=a.getBoundingClientRect(),q=w.getBoundingClientRect();if(r.top<q.top+40)w.scrollTop+=r.top-q.top-60;else if(r.bottom>q.bottom-20)w.scrollTop+=r.bottom-q.bottom+60}}
addEventListener('scroll',function(){if(!tick)tick=requestAnimationFrame(upd)},{passive:true});addEventListener('resize',upd);upd()})();
"""

def url(path):  # 절대 주소(사이트맵·canonical용)
    return (C['site_url'].rstrip('/') + '/' + path) if C['site_url'] else path

def page(path, title, desc, body, depth, img=None):
    pre = '/' if path == '404.html' else '../'*depth
    ads = f'<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={e(C["adsense_client"])}" crossorigin="anonymous"></script>' if C['adsense_client'] else ''
    canon = f'<link rel="canonical" href="{e(url(path))}">' if C['site_url'] else ''
    og = f'<meta property="og:image" content="{e(url(img))}">' if (img and C['site_url']) else ''
    search = '<meta name="claude:search" content="간호 공부 기록과 자동 채점 퀴즈를 모은 개인 학습 사이트. 분야별 카드 목록에서 질병·약물·영상 판독·검사·수술 노트를 골라 요약을 읽고 바로 객관식 퀴즈를 푼다. 흰 바탕에 정사각형 썸네일 카드가 분야별로 줄지어 있는 블로그형 공부노트.">'
    full = title if title == C['site_name'] else f"{title} | {C['site_name']}"
    html_ = f"""<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(full)}</title>{search if path=="index.html" else ""}<meta name="description" content="{e(desc)}">{canon}
<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}"><meta property="og:type" content="website">{og}
<link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><text y='.9em' font-size='90'>📗</text></svg>">
<link rel="stylesheet" href="{pre}style.css">{ads}</head><body>
<header class="top"><div class="w"><a class="logo" href="{pre}index.html"><i class="lx">천천히 꾸준히 </i><span>공부노트</span></a>
<nav><a href="{pre}index.html">공부노트</a><a href="{pre}quiz/index.html">퀴즈</a>{f'<a href="{pre}drug/index.html">약 사전</a>' if DRUGS else ''}<a href="{pre}wrong.html">오답노트<span class="wn-count" style="display:none"></span></a><a class="nx" href="{pre}about.html">소개</a></nav></div></header>
{body}
<footer><div class="w"><p>이 사이트의 의학 정보는 공부 기록이며 진료를 대신하지 않아요. 증상이 있거나 약을 바꾸려면 의사·약사와 상담하세요.</p>
<a href="{pre}about.html">소개</a><a href="{pre}privacy.html">개인정보처리방침</a><a href="{e(C['blog_home'])}" target="_blank" rel="noopener">네이버 블로그</a>
<p>© 2026 {e(C['site_name'])}</p></div></footer><script src="{pre}site.js"></script></body></html>"""
    f = OUT/path; f.parent.mkdir(parents=True, exist_ok=True); f.write_text(html_, encoding='utf-8')

def tag(c): n, d, l, _ = CAT[c]; return f'<span class="tag" style="background:{l};color:{d}">{n}</span>'
def card(p, pre):
    if not p.get('thumb'):
        n_, d_, l_, _ = CAT[p['cat']]
        p = dict(p, _ph=f'<div class="ph" style="background:{d_}"><span>{e(p.get("field",""))}</span><b>{e(p["title"][:28])}</b></div>')
    qn = f'<div class="qn">퀴즈 {len(p["quiz"])}문제</div>' if p['quiz'] else ''
    img = f'<img src="{pre}{e(p["thumb"])}" alt="{e(p["title"])}" loading="lazy">' if p.get('thumb') else p.get('_ph','')
    return f'<a class="card" data-c="{' '.join(p.get('cats') or [p['cat']])}" data-day="{p["day"]}" data-f="{e(p.get("field",""))}" data-o="{CAT[p["cat"]][3]}" href="{pre}p/{p["slug"]}.html">{img}<div>{tag(p["cat"])}<b>{e(p["title"])}</b><div class="qn">{e(p.get("field",""))}{" · 퀴즈 "+str(len(p["quiz"]))+"문제" if p["quiz"] else ""}</div></div></a>'
def bcard(p):
    link = p['blog_url'] or C['blog_home']
    img = f'<img src="../{e(p["thumb"])}" alt="{e(p["title"])}" loading="lazy">' if p['thumb'] else ''
    return f'<a class="card" href="{e(link)}" target="_blank" rel="noopener">{img}<div>{tag(p["cat"])}<b>{e(p["title"])}</b><div class="qn">네이버 블로그 ↗</div></div></a>'
def quizblock(qs, title, sub):
    data = json.dumps(qs, ensure_ascii=False).replace('</', '<\\/')
    return f'<section class="quiz" id="quiz"><h2>{e(title)}</h2><p>{e(sub)}</p><div class="qs"></div><div class="score"></div><div class="fin"><b></b><i></i><br><button>다시 풀기</button></div><script type="application/json">{data}</script></section>'
def ad(): return '<div class="ad"></div>'
def drugbox(n):
    if not n.get('drugs'): return ''
    return '<nav class="box dbox"><h2>이 노트에 나오는 약 · 약 사전</h2>' + ''.join(f'<a class="chip" href="../drug/{d["slug"]}.html">{e(d["name"])}<small>{e(d["cls"])}</small></a>' for d in n['drugs']) + '</nav>'

if OUT.exists(): shutil.rmtree(OUT)
OUT.mkdir()
shutil.copytree(ROOT/'static', OUT, dirs_exist_ok=True)
(OUT/'style.css').write_text(CSS, encoding='utf-8'); (OUT/'site.js').write_text(QUIZJS, encoding='utf-8')
EXTRA = True
(OUT/'.nojekyll').write_text('')
datestr = lambda d: datetime.date.fromisoformat(d).strftime('%Y년 %-m월 %-d일')

# 홈 (의학·간호) + 이탈리아어 칸
ITA = lambda n: n['kind']=='italian'
med = [n for n in notes if not ITA(n)]; ita = [n for n in notes if ITA(n)]
SEQS = {False: sorted(med, key=lambda n: (n['day'] or 9999, FO(n['field']), CAT[n['kind']][3])), True: sorted(ita, key=lambda n: n['day'])}
DATES = {n['day']: datestr(n['date']) for n in notes if n['day']}
DATES[0] = ''
qdays = [d for d in days if d and any(n['quiz'] for n in med if n['day']==d)]
DD = '<div class="ctl"><div class="dd"><button id="ddb" aria-haspopup="true" aria-expanded="false"><svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true"><path d="M3 6h18M6 12h12M10 18h4" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>정렬 기준 <span id="ddl"></span></button><div class="menu" id="ddm" hidden><p>정렬</p><button data-k="s" data-x="new">최신순</button><button data-k="s" data-x="old">오래된순</button>{group}</div></div></div>'
def listing(ns, key, with_quiz, group):
    used = [c for c in CAT if c != 'medical' and any(c in (n.get('cats') or [n['cat']]) for n in ns)]
    chips = ('<div class="chips"><button class="chip on" data-c="all">전체</button>' + ''.join(f'<button class="chip" data-c="{c}">{CAT[c][0]}</button>' for c in used) + '</div>') if len(used) > 1 else ''
    secs = ''
    for f in sorted({n['field'] for n in ns}, key=FO):
        fn = [n for n in ns if n['field']==f]
        secs += f'<section class="day"><h2>{e(f)} <small>{len(fn)}편</small></h2><div class="grid">{"".join(card(n,"") for n in fn)}</div></section>'
    meta = json.dumps(dict(key=key, fields=FORDER, dates={str(k):v for k,v in DATES.items()}, cats={c:[CAT[c][0],CAT[c][3]] for c in used}, quiz=qdays if with_quiz else []), ensure_ascii=False)
    g = ''
    return f'<script type="application/json" id="meta">{meta}</script>' + DD.replace('{group}', g) + chips + f'<div id="list">{secs}</div>'
mq = sum(len(n['quiz']) for n in med); iq = sum(len(n['quiz']) for n in ita)
total_q = mq + iq
page('index.html', C['site_name'], C['tagline'], f"""<main class="w"><section class="hero"><h1>매일 하나씩,<br>읽고 풀며 익히는 간호 공부노트</h1><p>{e(C['tagline'])}</p>
<a class="cta" href="quiz/index.html">질병별 퀴즈 풀기</a> <a class="cta ghost" href="#list">노트 둘러보기</a></section>
<div class="guide" id="guide"><button class="gx" aria-label="안내 닫기">×</button><h2>처음 오셨나요? 여기서 시작하세요</h2><ol><li><b>노트 고르기</b>: 아래 분야별 목록(심장·혈관, 호흡기, 여성간호…)에서 고르거나 주제 버튼(질병·약물·판독…)으로 추려 보거나, 검색창에 궁금한 말(예: 폐렴, 트로포닌)을 넣어 보세요.</li><li><b>노트 읽기</b>: 노트 위쪽 차례에서 필요한 부분만 골라 읽어도 돼요.</li><li><b>퀴즈 풀기</b>: 노트 아래 퀴즈를 풀면 바로 채점되고, 보기마다 왜 틀렸는지 해설이 나와요.</li><li><b>오답노트</b>: 틀린 문제는 이 기기에 자동으로 모여요. 위 메뉴 '오답노트'에서 다시 풀고, 맞히면 빠져요.</li></ol></div>
<input class="srch" id="q" type="search" placeholder="노트 검색 (질병·약 이름·검사·용어)" aria-label="노트 검색"><div id="sr" aria-live="polite"></div>
<p class="meta">의학·간호 공부노트 {len(med)}편 · 퀴즈 {mq}문제</p>{listing(med, 'homeView', True, True)}</main>""", 0)
if ita:
    page('italian.html', '여행 이탈리아어', '이탈리아 여행에서 바로 쓰는 이탈리아어를 하루 하나씩 발음·예문·퀴즈로 공부해요.', f"""<main class="w"><section class="hero"><h1>여행 이탈리아어</h1><p>이탈리아 여행에서 바로 쓰는 표현을 하루 하나씩, 한글 발음과 예문, 퀴즈로 익혀요.</p>
<a class="cta" href="p/{SEQS[True][0]['slug']}.html" style="background:#1F7A4D">처음부터 공부하기</a></section>
<p class="meta">이탈리아어 노트 {len(ita)}편 · 퀴즈 {iq}문제</p>{listing(ita, 'itaView', False, False)}</main>""", 0)

# 검색 데이터
def _plain(h): return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', h))).strip()
(OUT/'search.json').write_text(json.dumps([dict(t=n['title'], u=f"p/{n['slug']}.html", m=' · '.join(x for x in ['·'.join(CAT[c][0] for c in n['cats']), n['field']] if x), x=_plain(n['html'])) for n in med] + [dict(t=f"{d['name']}" + (f" ({', '.join(d['brands'])})" if d['brands'] else ''), u=f"drug/{d['slug']}.html", m=' · '.join(x for x in ['약 사전', d['cls'], d['sub']] if x), x=' '.join([d['en']] + d['aliases']) + ' ' + _plain(d['html'])) for d in DRUGS], ensure_ascii=False, separators=(',',':')), encoding='utf-8')
# 공부노트 페이지
for i, n in enumerate(notes):
    pre = '../'
    body_html = n['html'].replace('@IMG@/', pre)
    heads = []
    def _hid(m):
        heads.append(re.sub(r'<[^>]+>', '', m.group(1))); return f'<h2 id="s{len(heads)}">{m.group(1)}</h2>'
    body_html = re.sub(r'<h2>(.*?)</h2>', _hid, body_html)
    qbtn = f'<a class="cta" href="#quiz">퀴즈 {len(n["quiz"])}문제 바로 풀기 ↓</a>' if n['quiz'] else ''
    toc = (f'<nav class="box toc"><h2>차례</h2><ol>' + ''.join(f'<li><a href="#s{k+1}">{e(h)}</a></li>' for k, h in enumerate(heads)) + '</ol></nav>') if len(heads) > 2 else ''
    quiz = quizblock(n['quiz'], f'퀴즈 {len(n["quiz"])}문제', '보기를 누르면 바로 채점되고 해설이 나와요. 틀린 문제는 오답노트에 자동으로 모여요.') if n['quiz'] else ''
    blogs = f'<section class="day"><h2>쉽게 풀어 쓴 블로그 글</h2><div class="grid">{"".join(bcard(b) for b in n["blogs"])}</div></section>' if n['blogs'] else ''
    newer = next((x for x in reversed(notes[:i]) if x['cat']==n['cat']), None)
    older = next((x for x in notes[i+1:] if x['cat']==n['cat']), None)
    nm = CAT[n['cat']][0]
    pn = '<div class="pn">' + (f'<a href="{older["slug"]}.html"><small>← 이전 {nm}</small>{e(older["title"])}</a>' if older else '<span></span>') + (f'<a href="{newer["slug"]}.html" style="text-align:right"><small>다음 {nm} →</small>{e(newer["title"])}</a>' if newer else '') + '</div>'
    sq = SEQS[ITA(n)]; k = sq.index(n); a = sq[k-1] if k > 0 else None; b = sq[k+1] if k+1 < len(sq) else None
    pn = '<div class="pn">' + (f'<a href="{a["slug"]}.html"><small>← 이전 공부노트 ({e(a["field"])})</small>{e(a["title"])}</a>' if a else '<span></span>') + (f'<a href="{b["slug"]}.html" style="text-align:right"><small>다음 공부노트 ({e(b["field"])}) →</small>{e(b["title"])}</a>' if b else '') + '</div>' + pn.replace('class="pn"','class="pn sub"')
    same = [x for x in notes if x is not n and ITA(x)==ITA(n) and x['field']==n['field']]
    body = f"""<main class="n read"><article>{''.join(tag(c)+' ' for c in n['cats'])}<h1>{e(n['title'])}</h1><div class="meta">{e(n['field'])}</div>
<div class="qjump">{qbtn}</div>{drugbox(n)}{toc}{ad()}<div class="md">{body_html}</div>{quiz}{ad()}{blogs}{pn}
<section class="day"><h2>같은 분야 노트</h2><div class="grid">{''.join(card(x,pre) for x in same)}</div></section>
<p class="note">공부하며 정리한 내용이에요. 의료 정보는 진료를 대신하지 않으니 실제 판단은 담당 의료진과 상의하세요.</p></article></main>"""
    page(f'p/{n["slug"]}.html', n['title'], n['desc'], body, 1, n['thumb'])

# 약물 사전
if DRUGS:
    DG = C.get('drug_groups', {}); GO = C.get('drug_group_order', [])
    grp = lambda c: DG.get(c, '기타')
    classes = sorted(dict.fromkeys(d['cls'] for d in DRUGS), key=lambda c: (GO.index(grp(c)) if grp(c) in GO else 99, c))
    groups = list(dict.fromkeys(grp(c) for c in classes))
    rows = ''
    for c in classes:
        rows += f'<section class="day dcls" data-cls="{e(c)}" data-g="{e(grp(c))}"><h2>{e(c)} <small>{sum(d["cls"]==c for d in DRUGS)}개</small></h2>' + ''.join(
            f'<a class="drow" href="{d["slug"]}.html" data-s="{e(" ".join([d["name"], d["en"], d["cls"], d["sub"]] + d["brands"] + d["aliases"]).lower())}"><b>{e(d["name"])}</b> <span>{e(", ".join(d["brands"]))}</span><small>{e(d["sub"] or d["cls"])}{" · " + e(d["summary"][:60]) if d["summary"] else ""}</small></a>' for d in DRUGS if d['cls']==c) + '</section>'
    chips = '<div class="chips"><button class="chip on" data-c="all">전체</button>' + ''.join(f'<button class="chip" data-c="{e(g)}">{e(g)} <small>{sum(grp(d["cls"])==g for d in DRUGS)}</small></button>' for g in groups) + '</div>'
    page('drug/index.html', '약 사전', '질병 노트에 나오는 약을 성분명·상품명·계열로 찾아보는 약 사전', f'''<main class="n"><article><h1>약 사전</h1><p class="lead">노트에 나오는 약을 한 곳에 모았어요. 성분명이나 상품명으로 찾거나 분야를 골라 보세요.</p>
<input class="srch" id="dq" type="search" placeholder="약 이름 검색 (예: 플라빅스, 아픽사반)" aria-label="약 이름 검색">{chips}<div id="dl">{rows}</div><p id="dn" class="meta" hidden>맞는 약이 없어요.</p></article></main>''', 1)
    for d in DRUGS:
        heads = []
        def _hid(m):
            heads.append(re.sub(r'<[^>]+>', '', m.group(1))); return f'<h2 id="s{len(heads)}">{m.group(1)}</h2>'
        body_html = re.sub(r'<h2>(.*?)</h2>', _hid, d['html'].replace('@IMG@/', '../'))
        toc = (f'<nav class="box toc"><h2>차례</h2><ol>' + ''.join(f'<li><a href="#s{k+1}">{e(h)}</a></li>' for k, h in enumerate(heads)) + '</ol></nav>') if len(heads) > 2 else ''
        same = [x for x in DRUGS if x['cls']==d['cls'] and x is not d]
        rel = f'<section class="day"><h2>이 약이 나오는 노트</h2><div class="grid">{"".join(card(x, "../") for x in d["rel"])}</div></section>' if d['rel'] else ''
        sm = ('<div class="box dbox"><h2>같은 계열 약</h2>' + ''.join(f'<a class="chip" href="{x["slug"]}.html">{e(x["name"])}</a>' for x in same) + '</div>') if same else ''
        sub = ' · '.join(x for x in [d['en'], ('상품명 ' + ', '.join(d['brands'])) if d['brands'] else ''] if x)
        body = f'''<main class="n read"><article><a class="tag" href="index.html" style="background:#E4EAF7;color:#2B4C9B;text-decoration:none">{e(d['cls'])}{(' · ' + e(d['sub'])) if d['sub'] else ''}</a><h1>{e(d['name'])}</h1><div class="meta">{e(sub)}</div>
{toc}{ad()}<div class="md">{body_html}</div>{ad()}{rel}{sm}<p class="pn"><a href="index.html"><small>←</small>약 사전 전체 보기</a></p>
<p class="note">공부하며 정리한 내용이에요. 약을 시작·중단·변경할 때는 의사·약사와 상의하세요.</p></article></main>'''
        page(f'drug/{d["slug"]}.html', f"{d['name']}" + (f" ({d['brands'][0]})" if d['brands'] else ''), d['summary'] or f"{d['name']} 작용·용량·부작용·간호 포인트", body, 1)

# 퀴즈: 노트(질병)마다 한 페이지, 목록은 분야별
def qname(n): return re.split(r'[:,]| 총정리| 증상', n['title'])[0].strip()
qsecs = ''
for f in sorted({n['field'] for n in med if n['quiz']}, key=FO):
    rows = ''
    for n in [x for x in med if x['quiz'] and x['field']==f]:
        qs = n['quiz']; topics = ' · '.join(dict.fromkeys(q['c'] for q in qs))
        nb = sum(1 for q in qs if not any(not t.get('after', True) for t in q.get('g') or [])); na = len(qs) - nb
        rows += f'<a class="card" href="{n["slug"]}.html" style="flex-direction:row"><div><b>{e(qname(n))}</b><div class="qn">{len(qs)}문제{f' · 기본 {nb} · 심화 {na}' if na else ''} · {e(topics)}</div></div></a>'
        body = f"""<main class="n"><article><span class="tag" style="background:#eee">{e(n['field'])}</span><h1>{e(qname(n))} 퀴즈</h1>
<p class="lead">{e(topics)}에서 나온 {len(qs)}문제예요. 노트를 먼저 읽고 싶다면 <a href="../p/{n['slug']}.html">{e(n['title'])}</a>를 보세요.</p>
{ad()}{quizblock(qs, f'{qname(n)} 퀴즈', '보기를 누르면 바로 채점돼요. 틀린 문제는 오답노트에 자동으로 모여요.')}{ad()}</article></main>"""
        page(f'quiz/{n["slug"]}.html', f'{qname(n)} 퀴즈', f'{qname(n)} {topics} {len(qs)}문제 자동 채점 퀴즈', body, 1)
    qsecs += f'<section class="day"><h2>{e(f)}</h2><div class="grid" style="grid-template-columns:1fr">{rows}</div></section>'
page('quiz/index.html', '질병별 퀴즈', '질병별 자동 채점 퀴즈 모음', f'<main class="n"><article><h1>질병별 퀴즈</h1><p class="lead">분야를 고르고 질병을 누르면 퀴즈가 열려요. 기본 문제와 심화 문제(용어 뜻 보기가 있는 문제)를 골라 풀 수 있어요.</p>{qsecs}</article></main>', 1)

page('about.html', '소개', '공부노트 소개', f"""<main class="n"><article><h1>소개</h1>
<p class="lead">간호사가 매일 공부한 내용을 정리하는 곳이에요. 하루에 질병 하나와 관련 약물·영상 판독 용어·검사·수술/시술을 노트 한 편으로 묶어 공부해요. 여성·아동·정신간호 질병 노트도 분야별로 더해요.</p>
<p>글마다 핵심 요약과 자동 채점 퀴즈가 있고, 전체 글은 <a href="{e(C['blog_home'])}" target="_blank" rel="noopener">네이버 블로그</a>에서 볼 수 있어요.</p>
<p>의학 내용은 학회 지침·공신력 있는 자료를 확인해 정리하지만, 공부 기록이라 진료를 대신하지 않아요.</p></article></main>""", 0)
page('privacy.html', '개인정보처리방침', '개인정보처리방침', """<main class="n"><article><h1>개인정보처리방침</h1>
<p>이 사이트는 회원가입이 없고 이름·연락처 같은 개인정보를 직접 수집하지 않아요. 퀴즈 풀이 기록은 저장하지 않아요.</p>
<h2>광고와 쿠키</h2><p>이 사이트는 Google AdSense 등 제3자 광고를 게재할 수 있어요. Google을 포함한 제3자 공급업체는 쿠키를 사용해 사용자의 이전 방문 기록을 바탕으로 광고를 게재해요. 사용자는 <a href="https://adssettings.google.com" target="_blank" rel="noopener">Google 광고 설정</a>에서 맞춤 광고를 끌 수 있고, <a href="https://policies.google.com/technologies/ads" target="_blank" rel="noopener">Google 광고 정책</a>에서 자세한 내용을 볼 수 있어요.</p>
<h2>방문 통계</h2><p>방문자 수 확인을 위해 익명 통계 도구를 쓸 수 있으며, 개인을 식별하지 않아요.</p>
<p>시행일: 2026년 12월 20일</p></article></main>""", 0)
page('wrong.html', '오답노트', '퀴즈에서 틀린 문제를 주제별로 모아 다시 풀어요.', '<main class="n"><article><h1>오답노트</h1><p class="lead">퀴즈에서 틀린 문제가 자동으로 모여요. 주제를 골라 다시 풀고, 맞히면 노트에서 빠져요.</p><p class="meta">기록은 지금 쓰는 기기의 브라우저에만 저장돼요. 다른 기기와는 이어지지 않아요.</p><div id="wrongapp"></div></article></main>', 0)
page('404.html', '페이지를 찾을 수 없어요', '404', '<main class="n"><article><h1>페이지를 찾을 수 없어요</h1><p><a href="/">첫 화면으로 가기</a></p></article></main>', 0)

if C['site_url']:
    urls = ['index.html','quiz/index.html','about.html'] + [f'p/{n["slug"]}.html' for n in notes] + [f'quiz/{n["slug"]}.html' for n in med if n['quiz']]
    (OUT/'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + ''.join(f'<url><loc>{e(url(u))}</loc></url>' for u in urls) + '</urlset>', encoding='utf-8')
    (OUT/'robots.txt').write_text(f"User-agent: *\nAllow: /\nSitemap: {url('sitemap.xml')}\n", encoding='utf-8')
if C['adsense_client']:
    (OUT/'ads.txt').write_text(f"google.com, {C['adsense_client'].replace('ca-','')}, DIRECT, f08c47fec0942fa0\n", encoding='utf-8')
print('built', len(posts), 'posts', total_q, 'questions', len(notes), 'notes')
