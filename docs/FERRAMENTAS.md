# Ferramentas

Todas em `tools/`. A pasta de trabalho é `D:\VC2VI` e a do jogo é `C:\Users\nic\Desktop\vodka v0.4.13`: em outro PC, troque esses caminhos no começo dos scripts. Extras do Python: `numpy`, `Pillow` e `capstone`.

## 1. Tirar do GTA V

| Ferramenta | O que faz |
|---|---|
| `cwx` | programa em C# que usa o CodeWalker. Modos: `world2` (mapa inteiro em texto), `nodes` (trânsito), `tex` (texturas), `mesh` (um modelo). `CWX_LIGHTS=1` exporta só as luzes |
| `ny_split.py` | junta as exportações e corta em blocos de 200 m |
| `prep_all.sh` | roda tudo o que vem depois da exportação |
| `prep_interior.py` | escolhe as peças do banco e abre portas e cofre |
| `fix_alpha.py` | galhos finos continuam visíveis de longe |
| `texpng.py` | folha com as texturas exportadas |
| `bc3a.py` | lê a transparência de uma textura BC3 |

## 2. Escrever arquivos do GTA VI

| Ferramenta | O que faz |
|---|---|
| `zdr.py` | lê modelos e grava arquivos RSC8 soltos |
| `v2vi.py` | codifica vértices, meshlets, materiais e texturas |
| `ny_build.py` | monta o modelo de um bloco inteiro |
| `vitex.py`, `vtile` | texturas no formato do console |
| `ny_bound.py`, `embed_bounds.py`, `store_bounds.py` | fazem a colisão, embutem no modelo e a gravam sem compressão |
| `make_ny_ztyp.py` | registro dos modelos |
| `mm3.py`, `hashname` | calculam o nome de 64 bits e fazem o caminho inverso |
| `make_far.py`, `make_hills.py` | cenário distante e morros |
| `maptile.py`, `maptile_dump.py` | ilha no mapa do menu e moldes de mar |
| `gen_script.py`, `gen_npcs.py` | escrevem os scripts do jogo com posições, luzes e rota |
| `ground.py`, `topview.py` | altura do chão e vista de cima, sem abrir o jogo |

## 3. Construir e instalar

| Ferramenta | O que faz |
|---|---|
| `build_everything.sh` | tudo |
| `build_all.sh`, `build_interior.sh`, `build_missing.sh` | blocos, banco, só os que faltam |
| `build_bounds.sh`, `embed_all.sh` | colisão nova; recolocar a que já existe |
| `build_far.sh`, `build_far_bounds.sh`, `build_far_part.sh`, `build_hills.sh` | cenário distante, sua colisão, só partes, morros |
| `install.sh`, `run_game.sh` | copia para o jogo; copia, abre e continua o save |

## 4. Conferir antes de abrir o jogo

| Ferramenta | O que faz |
|---|---|
| `check_tiles.py`, `check_zdr.py` | relê os modelos e acusa erro |
| `check_bounds.py`, `find_holes.py` | colisão coerente; chão visível sem colisão |
| `find_floaters.py`, `decode_tile.py` | peças soltas no ar |
| `meshlet_radius.py`, `meshlet_survey.py` | tamanho dos meshlets; estatística dos originais |
| `bound_dump.py` | filtros e materiais da colisão original |

## 5. Testar no jogo sem ninguém no teclado

| Ferramenta | O que faz |
|---|---|
| `game.ps1` | `start`, `enter`, `state`, `stop`, `key`, `hold`, `turn`, `wheel`, `shot`, `pan`, `steal` |
| `wait_game.sh` | espera uma linha no log, com limite de tempo |
| `goto.sh`, `views.sh`, `pano.sh` | fotos: com o jogador, com câmera própria (a melhor), em volta |
| `drop_test.sh`, `drop_high.sh` | soltam o jogador e dizem se o chão segura |
| `corners.sh`, `find_edge.sh` | teste da zona de morte |
| `walker.sh`, `tour_shots.sh`, `hover.ps1` | fotos de pedestre, de passeio e do mapa do menu |
| `sheet.py`, `sheet6.py` | juntam fotos numa folha |
| `tries.sh` | repete uma tecla a cada tentativa do script de teste |
| `luau/testes/` | testes das luzes, dos morros e da direção |

## 6. Procurar nos arquivos do jogo

| Ferramenta | O que faz |
|---|---|
| `find_drawables.py`, `find_txd.py`, `find_embedded_tex.py`, `find_bounds.py`, `find_ztyp_with_names.py` | acham e recortam modelos, texturas, colisões e tipos num RPF9 |
| `carve_meta.py`, `meta7a.py`, `survey_meta.py`, `ztyp_dump.py` | recortam, leem e listam metadados |
| `rpf9_psin.py`, `decode_pso.py`, `pso_dump.py`, `pso_peek.py`, `pso_classify.py` | arquivos PSO |

## 7. Estudar o executável e a memória

Só leem. Quem escreve na memória é o plugin do mapa.

| Ferramenta | O que faz |
|---|---|
| `dis_at.py`, `xref.py`, `callers.py`, `pdata.py` | no arquivo: código num endereço, quem usa um dado, quem chama uma função, onde ela começa |
| `gmem.py`, `memfind.py`, `memxref.py`, `fdis.py`, `sig.py` | no jogo aberto: ler, procurar textos e números, achar usos, desmontar, buscar padrões |

## 8. Experimentos antigos

Guardados porque mostram como cada resposta foi achada: `make_test_zmap.py`, `make_test_ztyp.py`, `zdr_variants.py` (qual compactação o jogo aceita), `v2vi_bisect.py` (por que a malha ficava invisível), `bits.py`, `only.py`, `grid9.py` (qual peça some), `fix_boxes.py` (ordem das caixas), `stream_part.luau` (cópia do carregamento), `show_all.luau` (mostra todas as peças).

## Plugins

| Pasta | O que faz |
|---|---|
| `plugin/vc2vi_map` | ilha e nomes no mapa do menu. Em uso |
| `plugin/vc2vi_bounds` | aumentava a caixa de um objeto do jogo. Aposentado quando o `.ztyp` funcionou |

## O método que mais resolveu

1. Pegar um arquivo original que funciona.
2. Trocar **uma** parte dele pela nossa e testar no jogo.
3. Quando quebra, a parte trocada é a culpada. Comparar os bytes com muitos originais até a regra valer para todos.

Foi assim com a compactação, a camada do vértice, a posição e o primeiro campo do meshlet.
