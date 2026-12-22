# Mais línguas no modo "Ouvir o áudio"

## Intenção

Hoje o modo áudio só ouve inglês e só traduz para português (BR). O usuário quer
assistir vídeos, aulas e lives em outras línguas, com as **mesmas línguas do modo
"Ler legenda da tela"**.

## Objetivos

- Ouvir: inglês, espanhol, francês, alemão, italiano, russo, japonês, chinês, coreano
  (`langs.SOURCES`).
- Traduzir para: português (BR), inglês, espanhol, francês, alemão, italiano, russo
  (`langs.TARGETS`).
- Quem já usa inglês → português não baixa nada novo e não vê mudança de comportamento.
- "Instalar e iniciar" baixa só o que falta para a escolha (modelo de voz + tradutores).

## Fora do escopo

- Detecção automática da língua falada.
- Novas línguas além das do modo de tela.
- Mudar o modo de tela.

## Abordagens

1. **Reaproveitar `langs.route` e os pares Opus-MT do modo de tela; adicionar modelos
   Whisper multilíngues** (escolhida). Nada novo para manter na tradução; mesmo
   "(baixar)" e mesmo resumo do que falta.
2. Usar a tarefa `translate` do próprio Whisper para ir direto a inglês. Só serve para
   destino inglês e é menos estável em streaming; descartada.
3. Um tradutor multilíngue único (NLLB/M2M). Download grande e licença NC (NLLB);
   descartada.

## Design

**Configuração** (`config.py`): novas chaves `audio_src` (padrão `"en"`) e
`audio_tgt` (padrão `"pt"`), validadas contra `langs.SOURCES`/`langs.TARGETS`.
Separadas de `ocr_src`/`ocr_tgt` porque o vídeo ouvido e o vídeo lido costumam ser
diferentes.

**Modelos de voz** (`models.py`): nova lista de modelos multilíngues do Whisper
(faster-whisper, Hugging Face, MIT): `tiny`, `base`, `small` (recomendado), `medium`,
e `large-v3-turbo` (mais preciso, para placas fortes). As versões `.en` e o
`distil-large-v3` só entendem inglês.
- Fala em inglês: a caixa "Modelo" mostra a lista atual (`.en` + distil), como hoje.
- Outra língua: mostra só os multilíngues. Se o modelo salvo não serve para a língua,
  usa `small` (sem apagar a escolha salva para inglês: chave separada
  `model_multi`, padrão `"small"`).
- A tela "Modelos" ganha a seção dos multilíngues.

**Reconhecimento** (`asr.py`): `WhisperASR` recebe a língua; passa
`language=<código>` ao `transcribe`. Corte de frases também em `。！？`.

**Tradução** (`translate.py`, `engine.py`): o modo áudio usa
`make_translator(audio_src, audio_tgt)`. Inglês → português continua com o tradutor
grande atual (`opus_item("en","pt")` já devolve `TRANSLATOR`). Se origem = destino,
sem tradução (mostra o texto reconhecido).

**O que falta baixar** (`needs.py`): modo áudio = modelo de voz da escolha +
`langs.route(audio_src, audio_tgt)` não instalados.

**Janela** (`gui.py`): no cartão "Som do computador", duas caixas: "Fala em" e
"Traduzir para", com "(baixar)" como no modo de tela. Subtítulo da janela e tooltip
do botão "Ouvir o áudio" passam a citar as línguas escolhidas. "Mostrar original"
mostra o texto na língua falada.

**Japonês, chinês e coreano** (fala sem espaços entre palavras):
- `streamer.py` modo "estável": prefixo comum por caractere quando a origem não
  usa espaços.
- Texto original no overlay: limite por caracteres em vez de palavras (aprox.
  `max_words × 2` caracteres) para ja/zh.
- A tradução (destinos com espaço) continua limitada por palavras.

**Latência**: fora do inglês, dois tradutores em sequência (ex.: coreano → inglês →
português); a legenda chega um pouco depois. Aceito.

**Documentação**: README (pt e en): tabela de línguas e downloads.

## Fica com quem implementar

- Repositório exato do `large-v3-turbo` em CTranslate2 e tamanhos de download
  (conferir no Hugging Face).
- Texto exato das caixas e dicas.
- Testes: `langs`/`needs`/`config`/`asr` (corte de frases CJK)/`streamer` (estável
  CJK), e layout da janela com as novas caixas.
