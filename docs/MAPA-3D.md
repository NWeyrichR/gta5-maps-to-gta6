# Mapa 3D do menu

## Formato descoberto

O mapa do menu é uma grade de blocos de 1024 m, cada um num dicionário de modelos `.zdd` (RSC8 versão 0xB1).

- **Nome**: `minimap_n05e05_3d01_water_std`. `n05e05` é o bloco com y de 4096 a 5120 e x de 4096 a 5120. Ao sul e a oeste usa `s` e `w`.
- **Camadas**: `3d01_water_std`, `3d01_terrain_std`, `3d01_routes_std`, `3d01_buildings_std`, `3d01_buildings_individual`, `3d01_reflections`.
- **Peças dentro do arquivo**: chave = joaat do nome, por exemplo `maptile_3d01_terrain_std`, `maptile_3d01_routes_ab_std`, `maptile_3d01_routes_rail_std`, `maptile_3d01_buildings_std`. Cada camada procura **as chaves dela** no arquivo que recebeu.
- **Vértices**: posição, cor, normal e um código de 4 bytes que escolhe a cor numa paleta. Usamos `28000028` mar, `00050000` prédio, `0a23000a` estrada, `14280014` trilho, `28050028` terreno cinza com relevo, `3c05003c` branco liso, sem sombra.

## A grade na memória (build 1.0.2.1)

- Ponteiro do gerente das camadas: `imagem + 0x74572B0`.
- Cada camada: +0 lista de blocos, +8 e +0xA quantidade (504), +0x20 configuração (nome em +8).
- 24 linhas de **norte para sul** e 21 colunas de oeste para leste. `linha = 12 - floor(y / 1024)`, `coluna = floor(x / 1024) + 14`.
- Cada bloco: +0x20 índice do arquivo (22 bits baixos, `3fffff` = nenhum), +0x28 linha, +0x2A coluna, +0x30 dicionário carregado.

## Por que precisa de um plugin

A grade procura os nomes uma vez, na abertura. Um nome que só existe no mod é registrado depois, e o bloco fica vazio. Onde a ilha está, o jogo só tem arquivos de mar.

Por isso `tools/maptile.py` põe terreno, estradas e prédios **dentro do arquivo de mar** do mesmo bloco, e o plugin `vc2vi_map.asi` manda as camadas vazias usarem esse arquivo. Ele só escreve em blocos sem arquivo, confere a versão do jogo antes e anota tudo em `plugins/vc2vi_map.log`.

`maptile.py --swatch` desenha 18 quadrados com códigos de cor ao sul da ilha, para escolher cores.

## Nomes escritos no mapa

Os nomes usam as etiquetas do próprio jogo: letra, tamanho e zoom são os dele, sem marcador. Para mudar ou criar um nome, edite `plugins/vc2vi_labels.txt` e reinicie o jogo:

    <estilo> <x> <y> <z> <nome>

- `far`: letras grandes, visto de longe (como DISTRITO VICE-DALE)
- `town`: cidade
- `area`: bairro
- `spot`: um lugar só, visto de perto

Como funciona (build 1.0.2.1):

- Lista de etiquetas: ponteiro em imagem+0x74572D0, depois +0x199D0, depois +0x20. Nesse objeto, +0x88 é a lista e +0x90 a quantidade (137 no original).
- Cada etiqueta tem 0x40 bytes: +0 dois ponteiros do estilo já resolvido, +0x10 chave do texto, +0x14 estilo, +0x20 posição (x y z x).
- O jogo relê a lista a cada quadro e cria **uma etiqueta por chave de texto**. Chave repetida não aparece.
- Textos: imagem+0xAB4449C (quantidade), +0xAB444A0 (ids), +0xAB44480 (grupos), +0xAB44380 (arquivos). Cada tabela tem grupos de 0x110 bytes: 16 bytes de controle e 16 vezes chave + ponteiro para {vtable, texto}. O plugin usa vagas livres.
- `tools/memfind.py` procura textos e números na memória do jogo; `tools/sig.py` procura e desmonta código.
