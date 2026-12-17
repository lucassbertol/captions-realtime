# Instalar e iniciar

## Por quê
Baixar modelos é manual: Iniciar abre a tela Modelos (20+ itens) e a pessoa clica em
cada um. Quero: escolher o modo e o que quer, apertar um botão, e o app baixar o que falta
(com confirmação e progresso) e já iniciar.

## Como fica
- **Linha de estado no cartão do modo** (sempre atualizada ao trocar modo, língua ou
  modelo): "Tudo pronto" (ícone check) ou "Falta baixar: Tradutor, small.en · 1,3 GB"
  (ícone download).
- **Botão principal:** "Iniciar legendas" quando está tudo baixado; "Instalar e iniciar"
  quando falta algo.
- **Lista de modelos de voz** (Ajustes) mostra todos, com "(baixar)" nos que faltam.
- **Instalar e iniciar** abre uma janela pequena:
  - confirmação: lista do que será baixado (tamanho de cada um e total);
  - se houver placa NVIDIA sem a aceleração: opção "Aceleração por placa NVIDIA (sugerido)",
    já marcada, não obrigatória (decisão do usuário);
  - botões **Baixar e iniciar** / **Cancelar**.
- **Progresso** na mesma janela: item atual com barra ("small.en: 120 de 486 MB") e barra
  geral ("2 de 3 · 950 MB de 1,3 GB"); botão Cancelar.
- **Erro:** mostra o motivo e **Tentar de novo**, que retoma do item que falhou.
- **Ao terminar:** fecha e inicia sozinho (modo tela sem área marcada: pede a área).
  Se instalou a aceleração NVIDIA, o app reinicia e inicia as legendas sozinho.
- A primeira abertura não abre mais a tela Modelos; ela continua nos Ajustes para remover
  ou baixar outros.

## Não objetivos
Mudar como cada modelo é baixado (models.install continua igual).

## Abordagens
1. **Janela de confirmação + progresso reaproveitando models.install (escolhida).**
2. Baixar em segundo plano sem janela, progresso no botão: menos visível, cancelar e erro
   ficam confusos.
3. Manter a tela Modelos com itens pré-selecionados: continua manual.
