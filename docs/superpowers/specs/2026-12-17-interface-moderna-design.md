# Interface moderna e que cabe em qualquer tela

## Por quê
A janela atual tem 967 px de altura no modo áudio e 1162 px no modo tela, mais que um
monitor de 1080 e muito mais que um notebook de 768. O botão Iniciar divide a página com
uns 15 ajustes raros e o histórico. O objetivo: abrir, escolher o modo, apertar Iniciar e
esquecer a janela, em qualquer monitor.

## Objetivos
- Tela principal enxuta: só o que se usa sempre.
- Ajustes num painel separado, aberto por um botão de engrenagem.
- Histórico recolhido, abre por baixo quando a pessoa quiser.
- Visual moderno: cartões arredondados, um azul de destaque, tema escuro mantido.
- Símbolos sempre como ícones SVG, nunca emojis nem caracteres especiais (pedido do usuário).
- A janela nasce com no máximo ~85% da altura útil da tela; lembra tamanho e posição;
  se faltar espaço, o conteúdo rola em vez de ser cortado.

## Não objetivos
- Mudar o funcionamento (motores, overlay, modelos, atalho, bandeja).
- Trocar de biblioteca (continua PyQt5; o AppImage não cresce).
- Tema claro.

## Abordagens consideradas
1. **Tela enxuta + painel de Ajustes (escolhida).** Mais simples para quem só quer usar.
2. Abas no topo (Início · Legenda · Avançado · Histórico): tudo a um clique, mais
   rápido para quem mexe sempre, mas mostra mais coisa para quem só quer começar.
3. Reescrever em QML ou outra biblioteca: aumenta o AppImage e o risco, sem ganho real.

## Como fica
- **Cabeçalho:** ícone CC, "Legenda ao vivo", subtítulo com o par de línguas e botão de
  engrenagem (SVG).
- **Seletor de modo** segmentado: "Ouvir o áudio" | "Ler legenda da tela", com ícones SVG
  de alto-falante e de tela.
- **Cartão do modo:**
  - áudio: "Ouvir de" + botão atualizar (SVG) + medidor de nível;
  - tela: Legenda em → Traduzir para, Marcar área (+ área marcada), Cobrir a original.
- **Botão grande** Iniciar/Parar com ícone SVG play/stop; abaixo, uma linha de estado com
  um ponto colorido desenhado (não caractere) e a mensagem.
- **Histórico:** botão com seta SVG; recolhido por padrão, abre por baixo com Copiar/Limpar.
- **Painel de Ajustes** (cartões): Legenda na tela (tamanho, altura, fundo, máx. palavras,
  mostrar inglês, frase anterior, Ver exemplo, atalho), Reconhecimento de voz (modelo,
  processar na, sensibilidade, legenda estável, tempo), Leitura de tela (tempo), Modelos…
  Itens só do modo áudio somem no modo tela, como hoje. Abre ao lado da tela principal
  quando a tela tem largura; senão ocupa o lugar dela, com botão voltar.
- Mudanças continuam valendo na hora e sendo salvas.

## Tamanho
- Largura da coluna principal fixa e confortável (~440 px lógicos); fontes em pt (seguem
  a escala do sistema).
- Altura inicial = min(o que o conteúdo pede, 85% da altura útil da tela onde a janela abre).
- Conteúdo dentro de área de rolagem.
- Tamanho e posição salvos (`window` na config) e restaurados só se ainda couberem numa
  tela conectada; senão centraliza na tela principal.

## Deixado para quem constrói
Cores exatas, espaçamentos, desenho dos ícones, animações (opcionais).
