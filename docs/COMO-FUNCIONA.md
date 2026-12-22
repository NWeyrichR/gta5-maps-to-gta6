# Como funciona

## Posição

`x do VI = x do V - 800`, `y do VI = y do V + 9350`, `z do VI = z do V - 28`.

## Caminho dos arquivos

1. `tools/cwx` (C#, usa o CodeWalker) lê o GTA V e escreve malhas, texturas, luzes e o interior em texto simples.
2. `tools/ny_split.py` corta tudo em blocos de 200 m.
3. `tools/ny_build.py` escreve cada bloco como modelo do GTA VI (`.zdr`): meshlets, texturas (`vitex.py`) e materiais.
4. `tools/ny_bound.py` e `embed_bounds.py` fazem a colisão e a colocam **dentro** do modelo. Um `.zbn` solto é aceito, mas o jogo não o usa.
5. `tools/make_ny_ztyp.py` faz o registro dos modelos (`.ztyp`).
6. `scripts/vc2vi_probe.luau` cria e remove os blocos conforme o jogador anda.

## Perto e longe

- **Blocos completos** perto do jogador.
- **`vc2vi_farl`**: versão simples do mesmo bloco. **`vc2vi_faro`**: os arredores, até o horizonte. As duas têm colisão, para não cair ao correr de carro.
- O script escolhe a ordem de carga por onde o jogador vai estar em 2 a 7 s. O bloco nasce 200 m abaixo e sobe pronto, então nada se monta na frente da câmera.

## Texturas que apareciam erradas de longe

No GTA V, a borda da neve, as marcas de pneu e a sujeira somem aos poucos pela transparência dos vértices. O material usado no VI só sabe mostrar ou esconder cada ponto, então essas peças viravam faixas inteiras.

Correção (`fade_levels` e `fade_texture` em `ny_build.py`): 5 degraus, cada um com uma cópia da textura que mostra 20, 40, 60, 80 ou 100% dela, em manchas de borda suave. Cada nível de distância tem suas próprias manchas, para a proporção valer de longe também.

## Detalhes que custaram tempo

- Na lista de caixas do modelo, a caixa **geral vem primeiro**. Fora de ordem, o chão some perto da câmera.
- O limite é de 65535 triângulos por parte da colisão.
- Galhos finos: `fix_alpha.py` mantém a mesma área visível em todos os níveis da textura.
- Ângulos no script são em radianos: `atan2(-dx, dy)`.

## Chão com quatro texturas

O chão do GTA V mistura quatro texturas. O peso vem do verde (g) e do azul (b) da segunda cor do vértice: `(1-g)(1-b)`, `(1-g)b`, `g(1-b)`, `gb`. Nos materiais `2tex_blend`, onde o alfa da primeira cor é 0, g e b vêm de uma máscara (`lookupsampler`, segunda coordenada de textura, uma repetição a cada 100 m).

O material do VI usado aqui só tem uma textura. `terrain_layers` em `ny_build.py` corta os triângulos onde a mistura muda e desenha as camadas de cima com transparência pontilhada.

## Gelo do rio

As partes escuras do gelo são pontilhadas (30% cobertas) sobre um fundo azul-escuro (`vc2vi_riverbed`, feito da própria textura do gelo) 0,7 m abaixo. A neve por cima continua opaca, e a colisão continua no gelo.

## Morros, luzes e buracos (22/12/2026)

- **Leonida no horizonte:** a ilha não pode ir mais longe. Em 3400 8500 o próprio jogo mata o jogador em cerca de 60 s, e a leste acontece o mesmo depois de 5600. `SET_ALL_MAPDATA_CULLED` não esconde a cidade nesta versão. Solução: `tools/make_hills.py` copia os dois morros do oeste do GTA V (`plg_02_mountain_04/05`), 900 m para leste e girados para o sul (`vc2vi_farh`). Eles afundam no campo do lado da ilha e viram paredão até o mar do lado de Leonida.
- **Luz no pé do poste:** no GTA V a posição da luz é relativa a um osso do modelo (`BoneId`). O exportador ignorava isso em 48 das 252 luzes.
- **Luzes ao longe:** as 252 são desenhadas sempre que escurece. Não custou FPS (35,3 contra 36,3 com 3 luzes, na mesma cena).
- **Buracos no campo:** um triângulo grande passava da borda do bloco e sumia quando o bloco completo entrava. `make_far.py` agora repete a sobra na peça vizinha.
- Não recarregar `vc2vi_probe.luau` com o jogo aberto: cria uma segunda cópia da ilha e o jogo pode fechar.
- A malha do morro oeste acaba numa borda inclinada (`mesh_end`), então a altura cai a zero antes dela; sem isso o morro termina em parede. Uma terceira cópia fecha o noroeste.
- `tools/build_far_part.sh` refaz só as peças listadas em `out/far/changed.txt`.
- As fendas com água atrás dos campos do norte (2300 5650, por exemplo) já existem no GTA V.
