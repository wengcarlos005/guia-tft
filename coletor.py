#!/usr/bin/env python3
# Coletor do Guia TFT. Uso: python3 -I atualizar.txt PASTA_DO_SITE
# Le OP.GG, TFT Analytics, TFTguide, BunnyMuffins e tft.build; grava PASTA/meta.json e junta os icones em PASTA/icones.webp.
# Sai com erro, sem gravar nada, se alguma fonte essencial mudar de formato.
import sys, re, json, html, os, subprocess, datetime
from concurrent.futures import ThreadPoolExecutor
OUT = sys.argv[1]
from PIL import Image  # pip install pillow
IMG = OUT.rstrip('/') + '-icones'  # cache fora da pasta publicada
os.makedirs(IMG, exist_ok=True)

def get(url, binary=False):
    for _ in range(2):
        r = subprocess.run(['curl', '-sfL', '--compressed', '-m', '40', '-A', 'Mozilla/5.0', url], capture_output=True)
        if r.returncode == 0:
            return r.stdout if binary else r.stdout.decode('utf8', 'ignore')
    return b'' if binary else ''

def text(s):
    s = re.sub(r'(?is)<(script|style|svg)\b.*?</\1>', '', s)
    s = re.sub(r'(?i)<img[^>]*\balt="([^"]*)"[^>]*>', r'[\1]', s)
    s = re.sub(r'(?i)</(p|div|tr|li|h\d|section|td|th|a)>', ' | ', s)
    s = re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', s)))
    return re.sub(r'(\| ?)+', '| ', s)

URLS = dict(en='https://op.gg/tft/meta-trends/comps', pt='https://op.gg/pt/tft/meta-trends/comps',
  iten='https://op.gg/tft/meta-trends/item', itpt='https://op.gg/pt/tft/meta-trends/item',
  auen='https://op.gg/tft/meta-trends/augments', aupt='https://op.gg/pt/tft/meta-trends/augments',
  ta='https://tftanalytics.com/en/', taaug='https://tftanalytics.com/en/augments', tait='https://tftanalytics.com/en/items',
  odds='https://tftanalytics.com/en/tools/roll-odds', orn='https://tftguide.org/en/items/ornns',
  hold='https://bunnymuffins.lol/artifact-items/', build='https://tft.build/items/', champs='https://tft.build/champions/', chs='https://op.gg/tft/meta-trends/champion', bhome='https://tft.build/')
with ThreadPoolExecutor(8) as ex:
    P = dict(zip(URLS, ex.map(get, URLS.values())))
U = html.unescape
key = lambda s: re.sub(r'[^a-z0-9]', '', s.lower().replace('’', "'"))
num = lambda s: float(s.replace(',', '').replace('%', ''))
imgid = lambda i: key(re.sub(r'^DA_', '', i))

# ---- comps
def cards(page):
    out = []
    for a in re.findall(r'<article id="tft-comp-.*?</article>', page, re.S):
        c = {}
        c['tier'] = re.search(r'role="img" aria-label="(\w+)"', a).group(1)
        h = re.search(r'<h2.*?</h2>', a, re.S).group(0)
        c['id'] = re.search(r'data-comp-id="(\w+)"', a).group(1)
        c['n'] = U(re.sub('<[^>]+>', '', h)).strip()
        b = [U(re.sub('<[^>]+>', '', x)) for x in re.findall(r'<span data-slot="badge"[^>]*>(.*?)</span>', a, re.S)]
        c['style'], c['diff'] = (b + ['', ''])[:2]
        c['traits'] = [U(x) for x in dict.fromkeys(re.findall(r'aria-label="(\d+ [^"]+)"', a))]
        us = []
        for p in a.split('data-tft-frame="avatar"')[1:]:
            m = re.search(r'champion/(\w+)', p)
            if not m: continue
            nm = re.search(r'data-tft-frame="name"[^>]*>([^<]+)', p)
            it = re.findall(r'/item/(\w+)[^>]*>\s*<span[^>]*aria-label="([^"]+)"', p)
            us.append(dict(id=m.group(1), n=U(nm.group(1)) if nm else '', star=3 if '★★★' in p else 0,
                lock=1 if 'data-tft-frame="lock"' in p else 0, it=[i for i, _ in it]))
        seen = {}
        for u in us:
            if u['id'] not in seen: seen[u['id']] = u
        c['units'] = list(seen.values())
        t = text(a)
        g = lambda k: re.search(k + r'\s*([\d.,]+)', t)
        for k, l in (('avg', r'Avg\. place'), ('win', 'Win rate'), ('top4', 'Top 4 rate'), ('games', 'Games')):
            c[k] = num(g(l).group(1)) if g(l) else None
        out.append(c)
    return out
en, pt = cards(P['en']), cards(P['pt'])
ptn = {c['id']: c['n'] for c in pt}
tr = {}
for a, b in zip(en, pt):
    if a['id'] == b['id']:
        for x, y in zip(a['traits'], b['traits']): tr[x.split(' ', 1)[1]] = y.split(' ', 1)[1]
comps, seen = [], set()
for c in en:
    if c['n'] in seen or not c['units']: continue
    seen.add(c['n'])
    c['pt'] = ptn.get(c['id'], c['n'])
    comps.append(c)
assert len(comps) >= 15 and all(c['avg'] for c in comps[:10]), 'OP.GG comps mudou de formato'
patch = re.search(r'patch (\d+\.\d+\w?)', P['en']).group(1)
setn = re.search(r'Set (\d+)', P['en']).group(1)

# ---- custo dos campeoes
cost = {}
for m in re.finditer(r'champions/([a-z0-9-]+)/.*?(?=champions/[a-z0-9-]+/|$)', P['champs'], re.S):
    k = re.search(r'aria-label="(\d)-cost"', m.group(0))
    if k: cost.setdefault(key(m.group(1)), int(k.group(1)))

# ---- itens
def items(page):
    o = {}
    for r in re.findall(r'<tr.*?</tr>', page, re.S):
        m = re.search(r'aria-label="([^"]+)"[^>]*href="[^"]*/item/(\w+)"|href="[^"]*/item/(\w+)"[^>]*aria-label="([^"]+)"', r)
        if not m: continue
        v = [re.sub('<[^>]+>', '', x) for x in re.findall(r'<td[^>]*>(.*?)</td>', r, re.S)]
        o[m.group(2) or m.group(3)] = dict(n=U(m.group(1) or m.group(4)), v=v[1:5], u=[U(x) for x in dict.fromkeys(re.findall(r'title="([^"]+)"', r)) if x])
    return o
ie, ip = items(P['iten']), items(P['itpt'])
assert len(ie) > 80, 'OP.GG itens mudou de formato'
I = {}
for i, e in ie.items():
    I[i] = dict(en=e['n'], pt=ip.get(i, e)['n'], avg=num(e['v'][0]), top4=num(e['v'][1]), win=num(e['v'][2]), games=int(num(e['v'][3])), u=e['u'])
byname = {key(v['en']): i for i, v in I.items()}
tt = text(P['tait'])
rec = {}
for m in re.finditer(r'\| ([^|:]+?) \| : ([^|+]+?) \+ ([^|]+?) (?=\|)', tt):
    i = byname.get(key(m.group(1)))
    if i: rec[i] = [m.group(2).strip(), m.group(3).strip()]
for i, r in rec.items(): I[i]['r'] = r
assert len(rec) > 35, 'receitas'

# ---- numeros de cada campeao, e de cada campeao com cada item (OP.GG, ranqueado, todos os elos)
def chrows(page):
    o = {}
    for r in re.findall(r'<tr.*?</tr>', page, re.S):
        m = re.search(r'/champion/(\w+)"', r)
        if not m: continue
        v = [re.sub('<[^>]+>', '', x).strip() for x in re.findall(r'<td[^>]*>(.*?)</td>', r, re.S)]
        n = [x for x in v if re.fullmatch(r'[\d.,]+%?', x)][:4]
        if len(n) == 4 and n[1].endswith('%') and n[2].endswith('%'): o.setdefault(m.group(1), [num(n[0]), num(n[1]), num(n[2]), int(num(n[3]))])
    return o
CS = chrows(P['chs'])
assert len(CS) > 50, 'OP.GG campeoes mudou de formato'
cids = list(CS)
want = [i for i in I if '_Component_' not in i]
with ThreadPoolExecutor(6) as ex: IP = dict(zip(want, ex.map(lambda i: chrows(get('https://op.gg/tft/meta-trends/item/' + i)), want)))
for i, rows in IP.items():
    h = [[cids.index(c)] + v for c, v in rows.items() if c in CS and v[3] >= 50]
    if h: I[i]['h'] = sorted(h, key=lambda x: x[1])
assert sum('h' in I[i] for i in want) > len(want) * .7, 'OP.GG itens por campeao mudou de formato'

# ---- artefatos
ot, bt, ht = text(P['orn']), text(P['bhome']), text(P['hold'])
arts = {}
for m in re.finditer(r'\| \[([^\]]+)\]([SABCD]) \| \1 \| (.*?)(?=\| \[[^\]]+\][SABCD] \||TFTguide\.org was)', ot):
    d = m.group(3).split('|')
    arts[m.group(1)] = dict(n=m.group(1), g=m.group(2), stats=re.sub(r'\[([^\]]+)\]', r' \1 ', d[0]).strip(), desc=' '.join(d[1:]).strip())
assert len(arts) > 20, 'TFTguide artefatos mudou de formato'
hk = re.sub(r'\[[^\]]*\] \|', '|', ht).replace('’', "'")
hk = re.sub(r'(\| *)+', '| ', hk)
names = sorted(arts, key=len, reverse=True)
seg = re.split(r'\| (' + '|'.join(re.escape(n) for n in names) + r') (?=\|)', hk)
for n, body in zip(seg[1::2], seg[2::2]):
    h = [x.strip() for x in body.split('|') if x.strip()]
    h = [x for x in h if not x.startswith(('Share', 'twitter'))]
    k = next((q for q, x in enumerate(h) if x.startswith('Any ')), None)
    if k is not None and 'hold' not in arts[n]: arts[n]['hold'] = h[:k]
for n, a in arts.items():
    i = byname.get(key(n))
    if i: a['id'] = i

# ---- aumentos
def augs(page):
    o, t, lab = [], 'OP', ''
    for m in re.finditer(r'aria-label="([^"]+)"|tft-augment/([\w.-]+?)\.(?:png|jpg|webp)', page):
        if m.group(1):
            if m.group(1) in ('OP', 'S', 'A', 'B', 'C', 'D', 'X'): t = 'D' if m.group(1) == 'X' else m.group(1)
            lab = U(m.group(1))
        elif lab and (not o or o[-1][1] != lab): o.append((m.group(2), lab, t))
    return o
AE, AP = augs(P['auen']), augs(P['aupt'])
at = text(P['taaug'])
rar = {}
sp = re.split(r'\| (Prismatic|Gold|Silver) \(\d+\) \|', at)
for r, b in zip(sp[1::2], sp[2::2]):
    for m in re.finditer(r'(?:^|\|) ([^|]+?) \((\w) tier\): ([^|]+)', b): rar.setdefault(key(m.group(1)), (r[0], m.group(2), m.group(3)))
assert len(rar) > 100, 'aumentos TFT Analytics'
A = []
if len(AE) == len(AP):
    for (i, n, t), (j, p, _) in zip(AE, AP):
        q = rar.get(key(n), ('', '', ''))
        A.append(dict(en=n, pt=p, t=t, r=q[0], ta=q[1], d=q[2].strip()))

# ---- TFT Analytics (segunda opiniao)
TA, t0 = {}, text(P['ta'])
i0 = t0.find('Stats for all')
cur = ''
for m in re.finditer(r'\| ([SABCD]) Tier \||\[\]([^|\[\]]+?) \| ([\d.]+) \| ([\d.]+)% \| ([\d.]+)% \| ([\d.]+)%', t0[i0:]):
    if m.group(1): cur = m.group(1)
    else: TA[m.group(2)] = dict(t=cur, avg=float(m.group(3)), top4=float(m.group(4)))
nx = re.search(r'Patch (\d+\.\d+): ([A-Z][a-z]+ \d+, \d{4})', text(get('https://tftanalytics.com/en/comps')))
od = text(P['odds']); o = od[od.find('Shop odds by level'):]
odds = [[int(x) for x in m.groups()] for m in re.finditer(r'\| (\d+) \| (\d+)% \| (\d+)% \| (\d+)% \| (\d+)% \| (\d+)%', o)]
pool = [int(x) for x in re.findall(r'\d cost \| (\d+) \| \d+ \| \d+ \|', o)]

# ---- icones
art = {}
for pg in ('build', 'champs', 'bhome'):
    for u in re.findall(r'/assets/tft/[^" ?]*?\.webp', P[pg]): art[u.rsplit('/', 1)[1]] = u
ver = next(iter(art.values())).split('/')[3]
def fetch(j):
    f, us = j
    p = IMG + '/' + f
    if os.path.exists(p): return True
    for u in us:
        b = get('https://tft.build/assets/tft/' + ver + '/' + u, True)
        if b[:4] == b'RIFF':
            open(p, 'wb').write(b); return True
    return False
faces = {}
chn = {}
for pg in ('iten', 'chs'):
    for n, i in re.findall(r'aria-label="([^"]+)"[^>]*href="[^"]*/champion/(\w+)"', P[pg]) + [(n, i) for i, n in re.findall(r'href="[^"]*/champion/(\w+)"[^>]*aria-label="([^"]+)"', P[pg])]: chn[i] = U(n)
for n, i in re.findall(r'aria-label="([^"]+)"[^>]*href="[^"]*/champion/(\w+)"', P['iten']) + [(n, i) for i, n in re.findall(r'href="[^"]*/champion/(\w+)"[^>]*aria-label="([^"]+)"', P['iten'])]:
    faces[U(n)] = i
for c in comps:
    for u in c['units']: faces.setdefault(u['n'], u['id']); chn.setdefault(u['id'], u['n'])
for r in re.findall(r'<tr.*?</tr>', P['chs'], re.S):
    i = re.search(r'/champion/(\w+)"', r)
    if i and i.group(1) not in chn:
        w = [x for x in (U(re.sub('<[^>]+>', '', x)).strip() for x in re.findall(r'<td[^>]*>(.*?)</td>', r, re.S)) if re.search('[A-Za-z]', x)]
        if w: chn[i.group(1)] = w[0]
for i in cids: faces.setdefault(chn.get(i, i), i)
units = set(faces.values())
comp7 = {'B.F. Sword':'BFSword','Chain Vest':'ChainVest','Frying Pan':'FryingPan',"Giant's Belt":'GiantsBelt','Needlessly Large Rod':'NeedlesslyLargeRod','Negatron Cloak':'NegatronCloak','Recurve Bow':'RecurveBow','Sparring Gloves':'SparringGloves','Spatula':'Spatula','Tear of the Goddess':'TearOfTheGoddess'}
jobs = [(imgid(i) + '.webp', ['champions/' + i.lower() + '.webp']) for i in units]
jobs += [(imgid(i) + '.webp', ['items/' + i.lower() + '.webp']) for i in I]
jobs += [('component' + key(v) + '.webp', ['items/da_component_' + v.lower() + '.webp']) for v in comp7.values()]
with ThreadPoolExecutor(8) as ex: ok = dict(zip([j[0] for j in jobs], ex.map(fetch, jobs)))
miss = [k for k, v in ok.items() if not v]
det = get('https://op.gg/pt/tft/meta-trends/comps/' + (re.findall(r'/tft/meta-trends/comps/([a-z0-9-]+)"', P['en']) or ['bodyguard-jax'])[0])
cpt = {}
for u in ['bodyguard-jax', 'classical-jhin', 'juggernaut-vayne', 'jazz-jinx']:
    det += get('https://op.gg/pt/tft/meta-trends/comps/' + u)
for a, b in re.findall(r'alt="([^"]*)"[^>]*tft-item/DA_Component_(\w+)\.png', det): cpt[b] = U(a)
C = {k: dict(img='component' + key(v), pt=cpt.get(v, k)) for k, v in comp7.items()}

for c in comps:
    c.pop('id')
    for u in c['units']:
        if u['id'] in CS: u['k'] = cids.index(u['id'])
        nm = key(u['n'].split(' & ')[0]); u['c'] = cost.get(nm) or next((v for k, v in cost.items() if nm and (k.startswith(nm) or nm.startswith(k))), 0)
        u['img'] = imgid(u.pop('id')) if ok.get(imgid(u['id']) + '.webp') else ''
def cst(n):
    nm = key(n.split(' & ')[0].split(' (')[0]); return cost.get(nm) or next((v for k, v in cost.items() if nm and (k.startswith(nm) or nm.startswith(k))), 0)
F = {n: dict(img=imgid(i) if ok.get(imgid(i) + '.webp') else '', c=cst(n)) for n, i in faces.items()}
bitems = text(P['build'])
cur = ''
for m in re.finditer(r'\b([SABCD]) tier\b|(?<=\| )(?:\[[^\]]*\])? ?([^|\[\]]+?) (?=\|)', bitems):
    if m.group(1): cur = m.group(1)
    elif cur and m.group(2) in arts: arts[m.group(2)].setdefault('tb', cur)
for i, v in I.items(): v['img'] = imgid(i) if ok.get(imgid(i) + '.webp') else ''
used = sorted({x['img'] for x in list(F.values()) + list(I.values()) + list(C.values()) + [u for c in comps for u in c['units']] if x['img']})
rows = (len(used) + 15) // 16
sheet = Image.new('RGB', (16 * 96, rows * 96))
for q, n in enumerate(used):
    sheet.paste(Image.open(IMG + '/' + n + '.webp').convert('RGB').resize((96, 96), Image.LANCZOS), (q % 16 * 96, q // 16 * 96))
sheet.save(OUT + '/icones.webp', quality=82)
M = dict(icons=used, updated=datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%MZ'), patch=patch, set=setn,
  next=[nx.group(1), nx.group(2)] if nx else None, comps=comps, traits=tr, items=I, comp=C, arts=list(arts.values()), augs=A, ta=TA, faces=F, ch=[[chn.get(i, i)] + CS[i] for i in cids], odds=odds, pool=pool)
json.dump(M, open(OUT + '/meta.json', 'w'), ensure_ascii=False, separators=(',', ':'))
print('patch', patch, '| campeoes', len(CS), '| itens com campeoes', sum('h' in v for v in I.values()), 'de', len(want), '| linhas', sum(len(v.get('h', [])) for v in I.values()), '| comps', len(comps), '| itens', len(I), '| artefatos', len(arts), sum('hold' in a for a in arts.values()), sum('id' in a for a in arts.values()),
  '| aumentos', len(A), sum(1 for a in A if a['d']), '| TA', len(TA), '| odds', len(odds), pool, '| sem custo', {u['n'] for c in comps for u in c['units'] if not u['c']}, '| icones faltando', miss, '| proximo', M['next'], '| rostos', len(F), [n for n in F if not F[n]['img'] or not F[n]['c']], '| tb', [(a['n'], a.get('tb')) for a in arts.values()], '| comps pt', len(cpt), cpt)
