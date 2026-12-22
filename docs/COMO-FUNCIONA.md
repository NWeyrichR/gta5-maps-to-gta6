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
