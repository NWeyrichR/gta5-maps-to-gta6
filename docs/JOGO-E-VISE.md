# Como o jogo e o VISE se comportam

Medido no GTA VI 1.0.2.1 com VODKA 0.4.13 e VISE 0.9.5.

## Regras que valem para qualquer mapa novo

- **Objeto criado por script nasce solto:** cai e boia no mar. Congele com `FREEZE_ENTITY_POSITION` no mesmo instante em que ele existe.
- **Caixa do arquétipo:** a cópia é feita quando o objeto nasce. Trocar o modelo de um objeto pequeno do jogo não funciona bem, porque o jogo o esconde pela caixa antiga. Use um `.ztyp` próprio.
- **Memória:** 27 blocos grandes de uma vez derrubaram o jogo. Texturas até 512 px e só o que está perto.
- **Criar muitos objetos seguidos** trava o `vise_core`. Espere entre um e outro.
- **`.ztyp` novo exige VISE 0.9.5.** No 0.7.1 ele era registrado e o carregamento falhava (`failed to request the registered MapTypesStore resource`), mesmo com o arquivo certo.
- **Zona de morte:** longe demais no mar, o próprio jogo mata em cerca de 60 s, até com invencibilidade.

| Ponto | Resultado |
|---|---|
| 5600 4250, 5850 3850, 3400 8500 | morre em cerca de 60 s |
| 5400 4050, 2900 5750, 1500 4700 | 80 s sem morrer |

Teste com menos de 80 s não prova nada. O limite exato não é conhecido.

- **Neblina de calor:** das 10 às 16 h o jogo borra tudo além de 200 m.
- **Leonida ao longe:** `SET_ALL_MAPDATA_CULLED` e `OVERRIDE_LODSCALE_THIS_FRAME` rodam, mas não escondem a cidade.
- **Luzes:** `DRAW_LIGHT_WITH_RANGE` a cada quadro. 252 luzes: 35,3 FPS; 3 luzes: 36,3, na mesma cena.
- **Carros** dormem além de uns 130 m, e os `DELETE` não apagam carro criado por script.
- **Pedestres** fora de Leonida não têm física: vão em linha reta até o alvo, altura incluída.

## Luau do VISE

- Não use `vise.wait` dentro de `on_tick`: trava em `vise_core+0x16F36`. Conte quadros.
- Não existe `os`. Para tempo, `MISC::GET_GAME_TIMER`.
- Variáveis globais são só leitura: use `local`.
- Ângulos em **radianos**: `atan2(-dx, dy)`.
- "Nenhum" volta como código vazio, não `nil`: confira com `DOES_ENTITY_EXIST`.
- `_CREATE_OBJECT`, `_CREATE_PED` e `_CREATE_VEHICLE` entram numa fila e não devolvem o objeto: procure com `GET_CLOSEST_*`.
- NPC criado pode nascer invisível: `SET_ENTITY_VISIBLE` e `SET_ENTITY_ALPHA`.
- O script recarrega sozinho quando o arquivo muda. **Não faça isso com `vc2vi_probe.luau` com o jogo aberto:** ele cria uma segunda cópia da ilha.
- Números de 64 bits: monte por texto, o validador recusa o número escrito direto.
- Menu do VISE: Insert. F10 é do VODKA. Páginas próprias por `require("menu_bridge")`.

## Funções do jogo usadas

Chamada: `pcall(vise.native.call, "GRUPO::NOME", "assinatura", ...)`. Na assinatura: `h` objeto, `v3` posição, `f32`, `i32`, `u32`, `u64`, `b` sim/não, `buf` texto ou ponteiro; depois de `->` vem o retorno.

| Função | Assinatura |
|---|---|
| `CAMERA::CREATE_CAMERA_WITH_PARAMS` | `u32,v3,v3,f32,b,i32->i32` |
| `CAMERA::DESTROY_CAM` | `i32,b->` |
| `CAMERA::GET_GAMEPLAY_CAM_COORD` | `->v3` |
| `CAMERA::GET_GAMEPLAY_CAM_ROT` | `i32->v3` |
| `CAMERA::RENDER_SCRIPT_CAMS` | `b,b,i32,b,b,i32->` |
| `CAMERA::SET_CAM_ACTIVE` | `i32,b->` |
| `CLOCK::GET_CLOCK_HOURS` | `->i32` |
| `CLOCK::GET_CLOCK_MINUTES` | `->i32` |
| `CLOCK::PAUSE_CLOCK` | `b->` |
| `CLOCK::SET_CLOCK_TIME` | `i32,i32,i32,b->` ou `i32,i32,i32->` |
| `ENTITY::DELETE_ENTITY` | `buf->` |
| `ENTITY::DOES_ENTITY_EXIST` | `h->b` |
| `ENTITY::FREEZE_ENTITY_POSITION` | `h,b->` |
| `ENTITY::GET_ENTITY_ALPHA` | `h->i32` |
| `ENTITY::GET_ENTITY_COORDS` | `h,b->v3` |
| `ENTITY::GET_ENTITY_FORWARD_VECTOR` | `h->v3` |
| `ENTITY::GET_ENTITY_HEADING` | `h->f32` |
| `ENTITY::GET_ENTITY_HEALTH` | `h->i32` |
| `ENTITY::GET_ENTITY_MODEL` | `h->u64` |
| `ENTITY::GET_ENTITY_VELOCITY` | `h,i32->v3` |
| `ENTITY::IS_ENTITY_VISIBLE` | `h->b` |
| `ENTITY::SET_ENTITY_ALPHA` | `h,i32,b->` |
| `ENTITY::SET_ENTITY_ANGULAR_VELOCITY` | `h,v3->` |
| `ENTITY::SET_ENTITY_AS_MISSION_ENTITY` | `h,b,b->` |
| `ENTITY::SET_ENTITY_COLLISION` | `h,b,b->` |
| `ENTITY::SET_ENTITY_COORDS_NO_OFFSET` | `h,v3,b,b,b,f32->` |
| `ENTITY::SET_ENTITY_HEADING` | `h,f32->` |
| `ENTITY::SET_ENTITY_INVINCIBLE` | `h,b->` |
| `ENTITY::SET_ENTITY_LOAD_COLLISION_FLAG` | `h,b,b->` |
| `ENTITY::SET_ENTITY_ROTATION` | `h,v3,i32,b->` |
| `ENTITY::SET_ENTITY_VELOCITY` | `h,v3->` |
| `ENTITY::SET_ENTITY_VISIBLE` | `h,b->` |
| `GRAPHICS::DRAW_LIGHT_WITH_RANGE` | `v3,i32,i32,i32,f32,f32->` |
| `MISC::GET_GAME_TIMER` | `->i32` |
| `OBJECT::DELETE_OBJECT` | `buf->` |
| `OBJECT::GET_CLOSEST_OBJECT_OF_TYPE` | `v3,f32,u64,u64,b->h` |
| `PED::DELETE_PED` | `buf->` |
| `PED::GET_CLOSEST_PED` | `v3,f32,b,b,buf,b,b,b,b->b` |
| `PED::GET_PED_CAUSE_OF_DEATH` | `h->u64` |
| `PED::GET_VEHICLE_PED_IS_ENTERING` | `h->h` |
| `PED::GET_VEHICLE_PED_IS_USING` | `h,b->h` |
| `PED::IS_PED_DEAD_OR_DYING` | `h,b->b` |
| `PED::IS_PED_IN_ANY_VEHICLE` | `h,b,b,b->b` |
| `PED::IS_PED_IN_VEHICLE` | `h,h,b->b` |
| `PED::SET_BLOCKING_OF_NON_TEMPORARY_EVENTS` | `h,b->` |
| `PED::SET_PED_INTO_VEHICLE` | `h,h,i32->` |
| `PHYSICS::ACTIVATE_PHYSICS` | `h->` |
| `PLAYER::PLAYER_PED_ID` | `->h` |
| `STREAMING::HAS_MODEL_LOADED` | `u64->b` |
| `STREAMING::IS_MODEL_VALID` | `u64->b` |
| `STREAMING::REQUEST_MODEL` | `u64->` |
| `STREAMING::SET_MODEL_AS_NO_LONGER_NEEDED` | `u64->` |
| `TASK::TASK_GO_STRAIGHT_TO_COORD` | `h,v3,u64,u64,u64,u64,u64,u64,u64,u64->` |
| `TASK::TASK_VEHICLE_DRIVE_STRAIGHT_TO_POINT` | `h,h,v3,f32,f32,i32,b->` |
| `VEHICLE::GET_CLOSEST_VEHICLE` | `v3,f32,u64,i32->h` |
| `VEHICLE::SET_DISABLE_SUPERDUMMY` | `h,b->` |
| `VEHICLE::SET_VEHICLE_ENGINE_ON` | `h,b,b,b->` |
| `VEHICLE::SET_VEHICLE_FORWARD_SPEED` | `h,f32,b->` |
| `VEHICLE::SET_VEHICLE_ON_GROUND_PROPERLY` | `h,b,i32,b->b` |
| `VEHICLE::SET_VEHICLE_STEER_BIAS` | `h,f32->` |
| `VEHICLE::_GET_VEHICLE_STEERING_ANGLE` | `h->f32` |
| `VISE::_CLEAR_OBJECTIVE` | `u32->b` |
| `VISE::_CREATE_OBJECT` | `u64,v3,b->i32` |
| `VISE::_CREATE_PED` | `u64,v3,f32->i32` |
| `VISE::_CREATE_VEHICLE` | `u64,v3,f32->i32` |
| `VISE::_SHOW_OBJECTIVE` | `buf,i32->u32` |

`TASK_GO_STRAIGHT_TO_COORD` recebe na verdade um pacote de 80 bytes: destino, depois velocidade 1.0 e tempo -1 no mesmo valor de 64 bits, e o resto zero.

A lista completa, com endereços, vem com o VODKA em `profiles/natives.1.0.2.1.json`. Quando a assinatura não era conhecida, ela foi lida do código com `tools/dis_at.py`.

## Quedas e o que elas significam

O rastro fica em `%APPDATA%\app.skuza.vodka\logs\launcher.log`; o número depois de `larp-image` é o RVA. O log dos scripts é `vise.log`, na pasta do VODKA.

| Onde | Causa encontrada |
|---|---|
| `0x4DA6315` | ponteiro corrigido duas vezes (textura compartilhada) ou arquivo mal compactado |
| `0x19B5024` | arquivo RSC8 compactado do jeito errado |
| `0x325379` | material sem a marca `meta` em +4 |
| `0x4FF082F` | nível de detalhe usando material inexistente |
| `0x528A1F7` | registro +0xB0 com menos geometrias do que o modelo |
| `vise_core+0x16F36` | `vise.wait` em `on_tick`, ou objetos criados rápido demais |
| "no console layout" e `0xC0000409` | descrição de textura que o VODKA não reconhece |
| fecha ao carregar o save | quatro `.zmap` de versões diferentes instalados juntos |

## Outros endereços úteis (1.0.2.1)

| RVA | O que é |
|---|---|
| `0x258E220` | registro de arquivo de streaming |
| `0x28C6A60` | leitura do cabeçalho RSC8 |
| `0x4EFCAA0` | tamanho das páginas |
| `0x1331660` | tabela do descompressor |
| `0x3250DE` | tamanho da textura |
| `0x325270` | correção de ponteiros do material |
| `0x54BFF1` | uso da quantidade do registro +0xB0 |
| `0x74572B0`, `0x74572D0` | camadas e nomes do mapa do menu |
| `0x76D5CD0`, `0x76D5C98` | tabelas de modelos (do FasterMP) |
| `0xA92E780` | tabela de dicionários de modelos |

Data do executável no cabeçalho PE: `0x6AF783D4`. Os plugins conferem isso antes de mexer em qualquer coisa.
