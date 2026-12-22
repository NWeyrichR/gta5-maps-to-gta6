# Interior e trânsito

## Banco

O interior é o original do GTA V (`v_cashdepot`), com as mesmas peças, posições e escala. Fica em `4505.5 4159.3`, piso em z 54.5, dentro dos blocos `vc2vi_ny_26_m26_int` e `vc2vi_ny_26_m27_int`.

`tools/prep_interior.py` escolhe o que entra: 299 peças ficam e 25 saem, porque são de outra fase da missão, peças só de reflexo ou efeitos que o material do VI não faz (como o espelho, que virava um piso azul). O portão, o cofre e as portas internas ficam **abertos**, para dar para andar por tudo.

As paredes de fora do cofre só existem nas peças de reflexo do GTA V (`plogint_vau_refem`, `plogint_vaultdoo_refonly`, `plogint_co1_refem`), então as paredes delas entram. A face do lado do depósito (y 4167.4) não está em nenhum arquivo encontrado: é a parede do corredor espelhada. A porta dos fundos é `des_plog_door_end`, o estado depois da explosão.

## Cova do Brad

Usa a peça original da cova aberta (`plg_03_grave_dug`), em x 2455 a 2465, y 4773 a 4780.

## Trânsito

`tools/gen_npcs.py` tira o traçado da estrada dos nós de trânsito do próprio GTA V (237 pontos) e escreve `vc2vi_npcs.luau`.

- Até 6 carros e 6 pedestres por vez, criados de 90 a 115 m do jogador. Os carros são recolhidos aos 126 m e os pedestres aos 160 m: a partir de uns 130 m o jogo põe os carros para dormir, e os outros faziam fila atrás.
- O jogo não apaga esses carros (`DELETE_VEHICLE` e `DELETE_ENTITY` não fazem nada). Por isso um carro preso ou longe vai, com o motorista, para um depósito invisível (`DEPOT`) e volta em outro ponto livre da estrada.
- Os pedestres andam no acostamento plano (4,6 m do centro; a neve alta começa em 4,7). Eles não seguem o chão sozinhos, então o script mantém a altura (`level`).
- O motorista pode ficar invisível de novo depois de criado: a visibilidade é conferida a cada trecho (`show`).
- Os carros freiam para qualquer veículo à frente, também o do jogador.
- Cada carro segue ponto a ponto, uma faixa por sentido.
- O carro só anda com motorista: o script confere quem está no banco (`PED::IS_PED_IN_VEHICLE`) e tira carros vazios.
- NPCs criados por script podem nascer invisíveis: `ENTITY::SET_ENTITY_VISIBLE` e `SET_ENTITY_ALPHA` logo depois de criar.
- Antes de criar um carro, o script confere se o lugar está livre. Carro preso ou virado sai sozinho.
- `vc2vi_places.luau` mostra o nome na tela ao chegar. Os nomes escritos no mapa são do plugin `vc2vi_map` (veja MAPA-3D.md).
- Limite: não entram nas ruas laterais.

Natives principais do script, com a assinatura do VISE:

| Native | Assinatura |
|---|---|
| `TASK::TASK_VEHICLE_DRIVE_STRAIGHT_TO_POINT` | `h,h,v3,f32,f32,i32,b->` |
| `VEHICLE::SET_VEHICLE_ENGINE_ON` | `h,b,b,b->` |
| `VEHICLE::SET_DISABLE_SUPERDUMMY` | `h,b->` |
| `ENTITY::SET_ENTITY_LOAD_COLLISION_FLAG` | `h,b,b->` |
| `PHYSICS::ACTIVATE_PHYSICS` | `h->` |
| `VEHICLE::SET_VEHICLE_FORWARD_SPEED` | `h,f32,b->` |
| `TASK::TASK_GO_STRAIGHT_TO_COORD` | `h,v3` + 8 valores `u64` |
| `PED::SET_PED_INTO_VEHICLE` | `h,h,i32->` |

Achadas no executável, com a assinatura lida do código, mas **não usadas nem testadas** no script final: `TASK::_TASK_VEHICLE_DRIVE_TO_COORD_2` (`h,v3,f32,i32,i32,f32,f32->`), `TASK::_TASK_VEHICLE_GO_TO_POINT` (`h,h,v3,i32->`), `MAP::_ADD_PROP_TO_MINIMAP` (`u64,f32,f32,i32,i32->`), `MAP::_SET_PAUSEMAP_COORDS_WITH_RADIUS` (`v3,f32,b->`).

## Trânsito: o que foi medido em 22/12/2026

- **Pedestre fora de Leonida não tem física.** Ele vai em linha reta até o destino da tarefa, altura incluída. O destino precisa estar 1,0 m acima do chão real (`GROUND`, feito por `tools/gen_npcs.py`). Corrigir a altura por fora faz a pessoa quicar.
- **Carro:** virar com `SET_ENTITY_HEADING` zera a inclinação e dá tranco. Usar `SET_ENTITY_ANGULAR_VELOCITY`.
- **De longe:** carros nascem a 260-320 m e o script os leva pela estrada sem física até 108 m, onde a física assume. Pessoas nascem a 170-215 m. Fora da câmera, os dois podem nascer mais perto.
- **Roubo:** carro usado pelo jogador, ou com motorista fora ou morto, sai da lista na hora. Antes ele ia para o depósito (z 420, invisível) com o jogador dentro.
- "Nenhum carro" volta das funções do jogo como um código vazio, não como `nil`: conferir com `DOES_ENTITY_EXIST`.

## Direção dos carros (22/12/2026, segunda rodada)

- **Curva:** a rota é suavizada (um ponto a cada 4 m) e cada ponto tem velocidade máxima (`LIMIT`), com freada antes da curva. O carro mira um ponto da faixa logo à frente e gira em torno do eixo de trás.
- **Rodas:** o jogo esterça até o fim mesmo em curva leve, e isso parece drift. O script lê `_GET_VEHICLE_STEERING_ANGLE` (1 = tudo) e corrige com `SET_VEHICLE_STEER_BIAS`.
- **Batida:** se o carro perde velocidade ou é empurrado, o script larga ele por 1 s. Antes empurrava o que estivesse na frente.
- **Parado:** fica congelado enquanto o jogador está a pé; freio de mão não segura. Com o jogador dirigindo a menos de 25 m fica solto.
- **Obstáculo:** atrás de carro largado, ou do carro parado do jogador, espera 2 s e contorna se a outra faixa estiver livre.
- **Altura:** guardada por modelo em `ride`. Carro reaproveitado do depósito mantém o próprio modelo; trocar o nome dava pulo de até 31 cm quando a física ligava.
- **Roubo:** o motorista pode resistir; é a luta do próprio jogo (tecla R).

