# Legenda ao vivo EN → PT-BR (Linux) — design

## Intenção
Assistir vídeos/filmes em inglês de qualquer fonte (navegador, VLC, streaming) com legenda em português gerada na hora, sem depender de .srt. Tudo grátis e offline.

## Metas
- Latência o mais baixa possível (pedido explícito do usuário): texto parcial aparece enquanto a pessoa ainda fala.
- Leve: um script Python + install.sh com venv.
- Overlay estilo legenda, embaixo e centralizado, transparente e sem capturar clique.

## Não-metas
- Sincronia perfeita com o vídeo (sempre haverá ~1 s de atraso).
- Wayland (a máquina usa X11/Cinnamon).
- Outras línguas.

## Restrições da máquina
GTX 1650 Super 4 GB com CUDA, 12 núcleos, 15 GB de RAM, PipeWire com fontes `.monitor`, X11.

## Abordagens consideradas
1. **Trechos fixos (ex.: 3 s) → whisper → tradução.** Simples, mas a latência é de 3 s + processamento, e corta palavras ao meio.
2. **Streaming com janela crescente (escolhida).** A cada ~0,5 s retranscreve o enunciado atual (máx ~8 s) e mostra a tradução *parcial*; confirma o texto quando há silêncio (≥0,5 s) ou quando o buffer fica longo (confirma os segmentos completos e mantém só o último). O primeiro texto aparece ~0,7 s após o início da fala.
3. **Vosk (streaming nativo).** Latência mínima, mas a precisão em filmes (música, sotaques) é bem pior.

## Escolhas
- Captura: `parec` na fonte monitor padrão (ou `--source`), s16le 16 kHz mono.
- ASR: faster-whisper `small.en`, GPU, `int8_float16`, beam 1, sem condicionar em texto anterior. Detecção de fala por energia RMS (barata), com o `vad_filter` do whisper desligado nos parciais.
- Tradução: Argos Translate en→pt, com cache; traduz só quando o texto muda.
- Overlay: PyQt (Qt6), flags Frameless + StayOnTop + Tool + TransparentForInput, texto branco com contorno preto, até 2 linhas; linha confirmada anterior em cima e parcial atual embaixo; some após 4 s de silêncio.
- CLI: `--source`, `--model`, `--font-size`, `--show-en`, `--device`.

## Fica a critério de quem implementar
Os valores exatos dos limiares (RMS e silêncio) e o estilo fino do texto.
