# Construir de novo

Os scripts usam a pasta de trabalho `D:\VC2VI`. Precisa de Python 3, Git Bash, Rust, .NET e dos dois jogos instalados.

```bash
bash tools/prep_all.sh           # depois de exportar do GTA V com tools/cwx
bash tools/build_everything.sh   # blocos, interior, colisão, registro e script (jogo fechado)
python tools/maptile.py out/maptile
python tools/gen_npcs.py
(cd plugin/vc2vi_map && CARGO_TARGET_DIR=D:/VC2VI/plugin/target cargo build --release)
bash tools/run_game.sh           # instala (tools/install.sh), abre o jogo e continua o save
```

`maptile.py` precisa de blocos originais de mar como molde. `tools/maptile_dump.py` os salva da memória do jogo, com o mapa aberto sobre a região.

## Testar

- `tools/goto.sh x y z ângulo foto.jpg`: leva o jogador e fotografa
- `tools/drop_test.sh`: solta o jogador e diz se ficou de pé ou caiu
- `tools/game.ps1 start|stop|key|turn|shot|wheel`: abre, fecha, tecla, câmera, foto e zoom
