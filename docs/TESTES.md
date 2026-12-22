# Testes e problemas conhecidos

Testado em 21/12/2026, em 1280x720 numa placa de 8 GB: de 85 a 125 FPS nas fotos, 60 no menu (limite do próprio menu).

| Teste | Resultado |
|---|---|
| Mapa do menu, em 4 níveis de zoom | terreno, estradas, ponte e casas no lugar certo |
| Banco: ficar de pé, andar, bater na parede | passou |
| Banco: piso azul | corrigido |
| Cova do Brad | visível, com lápide e terra |
| Borda da neve, de perto e pela estrada ao longe | sem faixas nem pontilhado |
| Trânsito | 6 carros e até 6 pedestres, sem falha ao criar |
| Carro a 70 m/s por 2 km (teste anterior a esta versão) | não caiu |
| Luzes do cemitério e da cidade à noite (22/12) | no topo do poste, acesas de longe |
| Morros: jogador solto em 5 pontos (22/12) | parou em cima em todos |
| Trânsito refeito: 900 m com carro roubado (22/12) | nenhuma batida, ultrapassam |

## Fotos

![Mapa](fotos/mapa-3d.jpg)
![Banco](fotos/banco.jpg)
![Portão](fotos/portao.jpg)
![Cova](fotos/cova-do-brad.jpg)
![Estrada](fotos/estrada.jpg)
![Trânsito](fotos/transito.jpg)

## Problemas conhecidos

- **Trânsito:** só na estrada principal. Os carros contornam obstáculos parados, mas não entram nas ruas laterais.
- **Mapa do menu:** a costa é quadriculada, pois segue os blocos de 200 m. O branco puro da paleta não tem sombra, então o terreno ficou cinza claro.
- **Versão do jogo:** o plugin só age no build 1.0.2.1. Em outra versão, a ilha some do mapa do menu e o resto não depende dele.
- **Zona de morte:** o limite exato no mar não é conhecido.
- **Leonida:** ainda aparece voando alto ou do topo dos morros.
- Emendas escuras finas em alguns montes de neve.
- O bloco 16,-24 tem triângulos demais: os arbustos de neve dali não têm colisão.
- O save usado nos testes é o normal do jogador. O salvamento automático põe o personagem na ilha.
