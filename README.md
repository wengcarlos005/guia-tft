# Guia TFT do meta

Guia de Teamfight Tactics em português: comps, itens, artefatos, augments, early game, comps heroicas e situacionais, e busca.

**Site:** https://wengcarlos005.github.io/guia-tft/

- `site/`: a página. `meta.json`, `icones.webp` e `augments.webp` são gerados; `guia.json` tem os textos, escritos à mão.
- `coletor.py`: baixa os números de OP.GG, TFT Analytics, TFTguide, BunnyMuffins, TFT Ninja, tft.build e AITFT, do servidor chinês (`python3 coletor.py site`, precisa de Pillow).
- `montar.py`: confere os dados e monta o site (`python3 montar.py _site`).
- `.github/workflows/site.yml`: coleta e publica todo dia e a cada mudança na `main`. Se a coleta falhar, o site segue com os dados anteriores.

Os textos de `guia.json` não mudam sozinhos: revise-os a cada patch. A página avisa quando estão atrasados.

Guia de fã, sem endosso da Riot Games. Teamfight Tactics, suas imagens e marcas pertencem à Riot Games, Inc.
