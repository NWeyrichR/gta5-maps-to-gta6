# Interior e trânsito

## Banco

O interior é o original do GTA V (`v_cashdepot`), com as mesmas peças, posições e escala. Fica em `4505.5 4159.3`, piso em z 54.5, dentro dos blocos `vc2vi_ny_26_m26_int` e `vc2vi_ny_26_m27_int`.

`tools/prep_interior.py` escolhe o que entra: 299 peças ficam e 25 saem, porque são de outra fase da missão, peças só de reflexo ou efeitos que o material do VI não faz (como o espelho, que virava um piso azul). O portão, o cofre e as portas internas ficam **abertos**, para dar para andar por tudo.

## Cova do Brad

Usa a peça original da cova aberta (`plg_03_grave_dug`), em x 2455 a 2465, y 4773 a 4780.

## Trânsito

`tools/gen_npcs.py` tira o traçado da estrada dos nós de trânsito do próprio GTA V (237 pontos) e escreve `vc2vi_npcs.luau`.

- Até 6 carros e 6 pedestres por vez, criados de 110 a 175 m do jogador e removidos depois de 205 m. Mais longe que isso o jogo põe os carros para dormir.
- Cada carro segue ponto a ponto, uma faixa por sentido.
- Limites: eles não desviam entre si e não entram nas ruas laterais.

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
