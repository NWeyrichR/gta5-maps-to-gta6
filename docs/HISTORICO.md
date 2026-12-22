# Histórico

Horários de Brasília. Inclui o que deu errado, para ninguém repetir.

## 20/12/2026, noite: qual mapa e qual formato

- A ideia começou como levar Vice City do GTA IV. Trocada por North Yankton, direto do GTA V, como ilha no mar.
- **`.zmap` próprio:** o jogo registra e nunca carrega, porque só pede os mapas de uma grade pronta. Quatro versões juntas derrubaram o save. Caminho trocado: script cria as peças.

## 21/12, madrugada: o primeiro modelo

- **Compactação:** cerca de 6 rodadas de queda até achar o deflate puro com a versão nos tamanhos. Prova: um tablet original reempacotado apareceu.
- **Modelo invisível:** era o byte de camada na cor do vértice.
- **Textura derrubando o jogo:** tamanho zerado, bloco atravessando 64 KiB, nomes repetidos e lista compartilhada. Quatro causas diferentes.
- **Sem cor:** resolvido usando o material da máquina de refrigerante.
- **Rachaduras e cacos:** posição codificada errado e o primeiro campo do meshlet mal entendido.

## 21/12, manhã e tarde: um pedaço do mapa

- Primeiro bloco trocando o modelo de uma caixa de TV. Sumia por causa da caixa pequena dela. O plugin que aumentava a caixa funcionou, mas não bastou.
- **`.ztyp` próprio:** corrigidos a versão (0x7A) e o campo do nome (+0x78), e mesmo assim falhava. Só funcionou ao trocar o VISE 0.7.1 pelo 0.9.5.
- **Só apareciam feno e chão:** 1 de 21 arquivos do mapa tinha sido exportado. Depois, um segundo contador deixava desenhar só 2 partes por bloco.
- Blocos boiando no mar: passaram a ser congelados.
- Memória cheia com 27 blocos: passaram a existir só perto do jogador.

## 21/12, fim da tarde e noite: jogável

- Testes passaram a rodar sozinhos: abrir, carregar, fotografar e fechar.
- **Chão sumindo de perto:** a caixa geral estava no fim da lista.
- **Colisão:** o arquivo solto era aceito e ignorado. Vai embutida no modelo.
- **Morte depois de 1 minuto:** zona no mar. A ilha foi puxada de 5600 para 4500. Testes de 56 s tinham dado "seguro" por engano.
- Carregamento refeito: de 3 minutos para 10 a 15 segundos.
- Banco, cova do Brad, trânsito e ilha no mapa do menu.
- **Mapa do menu:** arquivos novos não apareciam porque a grade é montada antes. Resolvido com o terreno dentro do arquivo de mar e um plugin. As linhas vão de norte para sul; a primeira versão estava espelhada.

## 22/12: acabamento

- Neve com as quatro texturas, gelo do rio transparente, paredes do cofre de volta (tinham sido tiradas por engano, pelo nome).
- Nomes no mapa: primeiro foram marcadores, e o pedido era texto. Refeito com as etiquetas do próprio jogo.
- Carro roubado levava o jogador para o depósito escondido. Pessoas quicando: o script brigava com o jogo pela altura.
- Direção refeita: curvas com velocidade própria, correção das rodas, ultrapassagem.
- Luzes no lugar certo e acesas de longe, morros na frente de Leonida, buracos nos campos fechados.

## Enganos de diagnóstico

- A mancha perto da neve foi lida como nível de detalhe, depois como neblina de calor. Era o desbotado dos vértices, que o exportador jogava fora.
- "Testado e seguro" com menos de 80 s de teste não valia.
- Foto sem Leonida não prova nada se a câmera estiver no lugar errado; foto com ela também não, se o jogador tiver renascido lá.

## De onde veio ajuda

- [AmericasM](https://github.com/Vonsek/AmericasM): colisão, versão do `.ztyp` e campos do arquétipo.
- FasterMP: tabelas de modelos na memória e a caixa copiada na criação.
- GTA6-Asset-Info (notas SixNG): base do modelo e das texturas.
- 6to5m, CodeWalker, VODKA e VISE.
