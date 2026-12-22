# Formatos de arquivo do GTA VI

Tudo aqui vale para o build **1.0.2.1** (`game_scarlett_master.exe`, a versão de Xbox rodando pelo VODKA). Números em hexadecimal são deslocamentos em bytes; `RVA` é o endereço dentro do executável.

**Como ler:** sem marca = visto funcionando no jogo com os nossos arquivos. **(lido)** = tirado do código ou de arquivos originais, sem teste isolado. **(não sei)** = em aberto.

## 1. Identificadores

| Tipo | Conta |
|---|---|
| Nome de 32 bits | `joaat` do nome em minúsculas, como no GTA V |
| Nome de 64 bits (modelos, arquivos, texturas) | 64 bits baixos do MurmurHash3 x64 128, semente 0, nome em minúsculas (`tools/mm3.py`, `vise.mm3_64`) |

`tools/hashname` acha um nome digitável para qualquer valor de 64 bits.

## 2. Arquivo solto RSC8

É o formato que o VISE aceita em `mods/stream`.

```
+0   "RSC8"
+4   u32  versão
+8   u32  tamanho da página de sistema | versão >> 4
+12  u32  tamanho da página gráfica    | versão & 0xF
+16  UM fluxo deflate puro (windowBits -15): sistema + gráfico
```

- O tamanho é arredondado para 16 e guardado como `(n & 0x7FFF0000) | (n & 0xFFF0)`.
- **Página acima de 64 KiB:** completar até múltiplo de 64 KiB. O jogo aloca a parte grande e a pequena separadas; um dado no meio das duas derruba o jogo.
- O jogo confere a versão pelos 4 bits baixos dos dois tamanhos (RVA `0x258E292`). Se não bater, o modelo fica inválido.
- **Não funcionam:** zlib com cabeçalho, sem compressão, um fluxo por bloco como no RPF, e o cabeçalho `0x1F00 | versão` que o jogo monta para os arquivos dele.
- Ponteiros: `0x5xxxxxxx` = página de sistema, `0x6xxxxxxx` = página gráfica.

| Extensão | Conteúdo | Versão |
|---|---|---|
| `.zdr` | modelo | 0xB1 |
| `.zdd` | dicionário de modelos (mapa do menu) | 0xB1 |
| `.ztyp`, `.zmap` | tipos e posições | 0x7A |
| `.zbn` | colisão | 47 |
| `.ztd` | dicionário de texturas | 3 (lido) |
| `.zft` | fragmento | 98 (lido) |

O `.zbn` precisa ser gravado com deflate nível 0: o VISE exige o arquivo pelo menos do tamanho das páginas (`store_bounds.py`).

## 3. RPF9 (arquivos do jogo)

- O índice é criptografado. As ferramentas daqui não o abrem: varrem o arquivo procurando recursos.
- Um recurso começa em múltiplo de 4 KiB, com 16 bytes zero, e segue em fluxos zlib (`78 DA`) alinhados a 16 bytes, um por bloco de até 64 KiB.
- A página de sistema termina no primeiro fluxo que passa do valor em +8. Usar esse valor direto como tamanho dá errado.

## 4. Metadados (`.ztyp`, `.zmap`)

Marca `0DRP` + `0x7A` em +0x10. Tabela de estruturas em +0x28 (32 B cada), enumerações em +0x30, blocos em +0x38 (16 B: hash, tamanho, ponteiro), quantidades u16 em +0x48. Leitor: `tools/meta7a.py`.

| Estrutura | Hash | Tamanho |
|---|---|---|
| CMapData | `D3593FA6` | 0x460 |
| CEntityDef | `CE501483` | 0x90 |
| CMapTypes | `D98BB561` (nome em +0x28) | |
| CBaseArchetypeDef | `82D6FC83` | 0xB8 |

### Arquétipo (CBaseArchetypeDef)

| Campo | Conteúdo |
|---|---|
| +0x08 | chave de 64 bits do modelo |
| +0x10 | chave de 64 bits de colisão ou texturas (deixamos 0) |
| +0x20 | chave de 64 bits do arquivo do modelo |
| +0x38 | distância de visão |
| +0x40, +0x4C | caixa: mínimo e máximo |
| +0x58, +0x64 | esfera: centro e raio |
| +0x68 | flags |
| +0x70 | distância da textura HD |
| +0x74 | dicionário de texturas (joaat) |
| **+0x78** | **nome (joaat)** |
| +0x80 | dicionário de física: igual ao próprio nome quando há colisão |
| +0x84 | tipo: 2 = modelo |
| +0x88 | nome do arquivo (joaat) |
| +0x90 | extensões, 16 bytes |

Só preencha +0x80 se a colisão existir, senão o jogo espera por ela para sempre (lido no AmericasM).

### Posição (CEntityDef, lido)

+0x10 rotação inversa, +0x20 GUID, +0x38 posição, +0x44 arquétipo, +0x48 flags, +0x54/+0x58 escala, +0x60 distância, +0x7E nível de detalhe.

**`.zmap` novo não aparece.** O VISE registra, mas o jogo só pede os mapas de uma grade pronta (60, 512 e 1024 m). Por isso as peças são criadas por script.

## 5. Modelo (`.zdr`)

### Raiz

| Campo | Conteúdo |
|---|---|
| +0x10 | grupo de materiais |
| +0x20 | esfera |
| +0x30, +0x40 | caixa |
| +0x50 a +0x68 | níveis de detalhe: {ponteiro da lista de modelos, u16 quantidade} |
| +0x70 | 4 distâncias de troca |
| +0x80 a +0x8F | máscaras de desenho |
| +0xB0 | registro de streaming |
| +0xC8 | **colisão embutida** |

### Modelo

- +0x08 lista de geometrias, +0x10 u16 quantidade, +0x20 u16 material de cada geometria.
- **+0x18 caixas:** com mais de uma geometria, a caixa **geral vem primeiro**. Fora de ordem, cada peça é escondida pela caixa da vizinha e o chão some de perto.
- **+0x35 = n << 1 e +0x36 = n:** segundo contador. Se ficar o do molde, só essa quantidade é desenhada. Limite: 127 geometrias.

### Registro de streaming (+0xB0)

Cinco listas {ponteiro, u16, u16}: densidade de textura (4 floats por geometria), faixas de níveis, faixas de modelos, faixas de geometrias, caixas de 80 bytes. Precisa listar **todas as geometrias de todos os níveis**. O jogo usa essa quantidade para reservar pilha: valor menor derruba o jogo em `0x528A1F7`.

### Geometria (0xA0 bytes)

- +0x08 descritor dos vértices (fica em +0x50); +0x40 "view" {descritor dos índices, u16 meshlets, u16 triângulos, u32 remap << 8}; +0x90 tabela de 80 u32 com o deslocamento de cada fluxo.
- Descritor: +0x08 tamanho em u32, +0x10 tipo (`0x1601` vértices, `0x1380` índices), +0x18 ponteiro gráfico.
- Caminho até os índices: geometria+0x40 → view → descritor+0x18. Pular um passo apagou 141 KB da nossa própria malha.
- Tabela: [4] normal, [16] fluxo 6, [20] fluxo 8, [24] cor, [28] UV, [78] = `(vértices * 4) << 8 | 0x71`.

### Vértices (bloco `0x4042`)

Fluxo `k` em +4k: `(deslocamento / 2) << 8 | formato`. Ordem igual à original: posição, normal, 6, 8, cor, UV.

| Fluxo | Formato | Conteúdo |
|---|---|---|
| 0 | 0x42 | posição, u64 |
| 1 | 0x26 | cor; **o byte 2 é índice de camada**: errado, a malha fica invisível |
| 2 | 0x21 | normal octaédrica: x bits 0-9, y 10-19, bit 31 ligado |
| 3 | 0x28 | UV, s16 / 8192: só vai de -4 a 4 |
| 6 | 0x26 | `FF000000` |
| 8 | 0x25 | 2 |

Posição: valor 0 = bits 8-31; valor 1 = bits 32-47 (alto) + 0-7 (baixo); valor 2 = bits 48-63, só 16 bits. Base em +0x60, eixo de 16 bits em +0x6C, passo em +0x70. Ordem dos eixos: (a+1, a+2, a).

- **Usar sempre a = 2.** Com outro eixo, peças apareceram deitadas ou no céu, embora os originais usem outros.
- **Uma régua só para todas as peças:** passo em potência de 2 e origem em metro inteiro. Com uma régua por peça, as bordas não encostam e surgem linhas escuras.
- **UV:** o chão do GTA V chega a 88. É preciso cortar ou deslocar, senão vira listra.

### Meshlets

Cabeçalho de 12 bytes: u16 n, `0x8000`, u16 triângulos, 0, u16 remap, 0. Depois n descritores de 16 bytes, um u32 por triângulo (3 índices de 7 bits + meshlet nos bits 21-31) e o remap u16.

| Descritor | Conteúdo |
|---|---|
| +0 u16 | **`(triângulos - 1) << 7 \| (vértices - 1)`** |
| +2 f16 | raio |
| +4, +6 u16 | início do remap e dos triângulos |
| +8 u32 | centro x (bits 0-11), y (12-23), escala (28-31) |
| +12 u32 | centro z (bits 0-11) |

- O primeiro campo foi conferido em 222 de 222 meshlets originais. Achávamos que era um cone de visão, e isso causou rachaduras e polígonos soltos.
- Centro em metros: `(q - 0x7FF) / 16`, ou seja, ±128 m da origem. Peças maiores usam raio enorme (`RAD_ADD=9000`) para nunca serem escondidas. No mapa do menu a escala é `2^(código - 4)` m.
- Limites: 128 vértices e 128 triângulos por meshlet, 2048 meshlets por geometria (64 no mapa do menu). Raio de até 9 m para não sumir de perto.

### Material

- Registro de 0x40 bytes: +0 hash, +4 marca `meta` (`0x6D657461`), +0x08 constantes, +0x10 texturas, +0x20 parâmetros, **+0x39 fila de desenho**, +0x3C máscara `0xFF00 | 1 << fila`, +0x3A tamanho das constantes.
- **Fila 0** = opaco. **Fila 3** = recorte por alfa em 0,5 (árvores, cercas, decalques). Não achamos transparência gradual: ela é imitada com pontilhado.
- Cada material precisa da **própria cópia** da lista de texturas. Compartilhada, o jogo corrige os ponteiros duas vezes e fecha em `0x4DA6315`.
- Os outros níveis de detalhe não podem apontar para um material que não existe: queda em `0x4FF082F`.
- **Cor:** o material comum dos objetos só usa o brilho da textura e pinta com uma paleta, então tudo fica cinza. O da máquina de refrigerante (`0x512937B5`) tem uma segunda camada em cores, e é o que usamos.

| Parâmetro | Hash |
|---|---|
| `diffusetex` | `C8E8C282` |
| `diffusetex2` (cor) | `0DF47048` |
| normal | `1E77BF4C` |
| `speculartex` | `C6F46E79` |
| `tintpalettetex` | `2C8D7182` |

## 6. Texturas

- Vão embutidas no modelo: dicionário no grupo de materiais +0x08, chaves joaat em ordem.
- Estrutura de 0x70 bytes: +0x08 e +0x0C tamanho, +0x18 dados, +0x38 largura e altura, +0x3F formato DXGI (71 BC1, 77 BC3, 98 BC7), +0x42 níveis. O tamanho é `(u16 +0x0C & 0xFFF) * u32 +0x08`; zerado, o VODKA recusa.
- Os dados são embaralhados no modo do console `SW_4KB_S` (5). `tools/vtile` faz isso com o código do próprio VODKA. Níveis menores que 16 blocos de lado ficam de fora.
- **Nome único por arquivo.** Duas texturas com o mesmo nome carregadas juntas derrubam o jogo.

## 7. Colisão (`.zbn`)

- O jogo usa a colisão **embutida no modelo** (+0xC8), com o dicionário de física do arquétipo igual ao nome. Um `.zbn` solto é aceito, mas não é usado para objetos.
- O molde traz a caixa dele (37 cm): tem que ser trocada.
- Raiz de 176 bytes, tipo 6: +112 filhos, +120/+128 matrizes, +136 filtros, +152 quantidade, +160 árvore (só com mais de 5 filhos). De 1 a 16 filhos.
- Filho de 336 bytes, tipo 5: +17 = `0x41`, +136 faces (16 B: 3 índices e 3 vizinhos), +144 passo, +160 centro, +176 vértices s16, +208/+212 quantidades, +240 material, +304 árvore (até 4 triângulos por folha).
- Filtro para andar: `3E 0 7F33E40 20`. Material mais comum: `0x74CE`. Último valor da matriz = 0.
- Limite de 65535 triângulos por filho. Só um lado é sólido: sentido anti-horário visto de cima.

O desenho geral veio do código do AmericasM; o embutimento, o filtro, o `0x41` e a matriz vieram de comparar com originais.

## 8. Mapa do menu

Está em [MAPA-3D.md](MAPA-3D.md).
