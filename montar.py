"""Confere os dados e monta a pasta publicada: python3 montar.py SAIDA"""
import json, re, shutil, sys
from pathlib import Path

raiz, saida = Path(__file__).parent, Path(sys.argv[1])
m = json.loads((raiz / 'site/meta.json').read_text('utf8'))
g = json.loads((raiz / 'site/guia.json').read_text('utf8'))
assert len(m['comps']) >= 15 and len(m['items']) >= 80 and len(m['arts']) >= 20, 'dados incompletos'
assert all(c['avg'] and c['top4'] and c['win'] for c in [c for c in m['comps'] if not c.get('src')][:10]), 'comps sem numeros'
assert sum('h' in v for v in m['items'].values()) >= 80, 'itens sem numeros por campeao'
assert g['comps'] and g['sit'], 'guia vazio'

saida.mkdir(parents=True, exist_ok=True)
for pasta in ('site', 'app'):
    shutil.copytree(raiz / pasta, saida, dirs_exist_ok=True)

h = (saida / 'index.html').read_text('utf8')
h, n = re.subn(r'<meta name="claude:search"[^>]*>', '''<meta name="description" content="Guia de TFT em português: comps do meta, itens, artefatos do Ornn e augments do patch atual.">
<meta name="theme-color" content="#14161a"><meta property="og:title" content="Guia TFT do meta"><meta property="og:description" content="O que jogar agora no TFT: comps, itens, artefatos e augments.">
<link rel="manifest" href="manifest.webmanifest"><link rel="icon" href="icon-192.png"><link rel="apple-touch-icon" href="icon-180.png">''', h)
assert n == 1
assert h.count('</body>') == 1
h = h.replace('</body>', "<script>if('serviceWorker' in navigator)navigator.serviceWorker.register('sw.js').catch(()=>{})</script></body>")
(saida / 'index.html').write_text(h, 'utf8')
print('site montado: patch', m['patch'], '|', len(m['comps']), 'comps | textos do patch', g['patch'])
