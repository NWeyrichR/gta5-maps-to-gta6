# North Yankton no GTA VI

Port de teste de **North Yankton** (GTA V) para o **GTA VI** no PC, como uma ilha no mar.
Roda pelo **VODKA 0.4.13 / VISE 0.9.5**, no build **1.0.2.1** do jogo.

> Este repositório tem **só as ferramentas, os scripts, o plugin e a documentação**.
> Os modelos, texturas e colisões convertidos vêm de arquivos da Rockstar e **não** estão no GitHub. Quem tiver os dois jogos gera tudo com os scripts daqui.

## O que tem

| Parte | Estado |
|---|---|
| Ilha inteira, de perto e de longe, com colisão | funciona |
| Interior do depósito/banco do prólogo, mesmas peças e posições do GTA V | funciona |
| Cova do Brad | funciona |
| Ilha no mapa 3D do menu, com terreno, estradas e prédios | funciona (versão simples) |
| Carros e pedestres na estrada principal | funciona (versão de teste) |
| 252 lâmpadas originais, acesas ao anoitecer e visíveis de longe | funciona |
| Morros escondendo Leonida no horizonte | funciona do chão; do alto a cidade ainda aparece |

## Onde fica

Centro da ilha: `4500 4250 73`. Vai de x 1400 a 5400 e de y 3750 a 5750.

| Lugar | Coordenada |
|---|---|
| Estrada em frente ao banco | 4501 4249 52 |
| Portão do banco | 4521 4161 55 |
| Cofre | 4498 4161 55 |
| Cova do Brad | 2460 4776 90 |
| Estrada principal | de 2041 4544 até 4923 4210 (2951 m) |

**Cuidado:** longe demais no mar (por exemplo `5600 4250` ou `3400 8500`) o próprio jogo mata o jogador depois de uns 60 s.

## Teclas

- **F5**: segura a hora (8 h, 18 h, 22 h); mais uma vez solta o relógio, que é o normal
- **F12**: liga e desliga carros e pedestres

## Instalar

Com o jogo fechado, copie o conteúdo de `mod-pronto` para dentro da pasta `vodka v0.4.13` (as pastas `mods`, `scripts` e `plugins` se juntam). `mod-pronto` só existe na cópia local, no disco D.

## Documentação

**Descobertas**

- [Formatos de arquivo do GTA VI](docs/FORMATOS.md): RSC8, modelos, texturas, colisão, tipos
- [Como o jogo e o VISE se comportam](docs/JOGO-E-VISE.md): limites, funções, quedas e endereços
- [Ferramentas](docs/FERRAMENTAS.md): o que cada script faz
- [Histórico](docs/HISTORICO.md): o que foi tentado, falhou e funcionou

**O projeto**

- [Como funciona](docs/COMO-FUNCIONA.md): conversão, blocos, colisão, carregamento
- [Mapa 3D do menu](docs/MAPA-3D.md): formato descoberto e o plugin
- [Interior e trânsito](docs/INTERIOR-E-TRANSITO.md)
- [Construir de novo](docs/CONSTRUIR.md)
- [Testes e problemas conhecidos](docs/TESTES.md)

## Código de terceiros

`tools/vtile/src/texture.rs` vem do VODKA e mantém a licença indicada no topo do arquivo. `tools/cwx` usa a biblioteca do CodeWalker, que não está incluída.
