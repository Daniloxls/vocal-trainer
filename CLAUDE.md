# Contexto do projeto (para o Claude Code)

Dono: Danilo (brasileiro, escreve em português ou inglês; responda em português). Está aprendendo a cantar com foco em teatro musical.
A ferramenta é usada por ele no dia a dia e mostrada à professora, que usa principalmente o celular.

## Regras do projeto
- Entrega final é **um único HTML autocontido** em `dist/`, sem dependências externas e sem rede.
- Edite `src/`, rode `python3 build.py`, rode os testes. Nunca edite `dist/` nem `index.html` à mão: `build.py` gera os dois. O `index.html` da raiz é o que o GitHub Pages publica (https://daniloxls.github.io/vocal-trainer/); commitar os dois, junto com `sw.js`, `manifest.webmanifest` e `icon-*.png` da raiz (também gerados).
- Todo texto visível passa pelo dicionário `I18N` (`en` e `pt`) com `t()`; atributos `data-i18n`, `data-i18n-html`, `data-i18n-title`, `data-i18n-ph`. Novas strings entram nos dois idiomas.
- Nomes de nota passam por `noteName()` (letras ou dó-ré-mi conforme a preferência). Decimais em português usam vírgula.
- Preferências e dados ficam em `localStorage` com `store.get/set` (chaves `vpt-prefs`, `vpt-range`, `vpt-log`, `vpt-goal`).
- Precisa funcionar no celular: toque, pinça, `touch-action`, layout estreito.
- O som de piano vem de amostras CC BY 3.0 (Zenph / FreePats). Mantenha os créditos na página.
- Os demais instrumentos (cordas, baixo, órgão, violão, piano elétrico, violino, violoncelo, coro, metais, flauta, bateria) vêm do soundfont MuseScore_General (licença MIT, FluidR3), extraídos por `tools/make_instruments.py` para `assets/instruments.json` (o `.sf3` de 36 MB não fica no repo: https://ftp.osuosl.org/pub/musescore/soundfont/MuseScore_General/MuseScore_General.sf3). Nada de instrumentos sintetizados à mão. Mantenha os créditos e o aviso MIT (comentário no fim do HTML e `assets/INSTRUMENTS-LICENSE.txt`).

## Como funciona (resumo)
- Detecção: YIN (limiar 0.15, confiança > 0.7, 70–1100 Hz), mediana de 3 quadros, erro em cents com dobra de oitava opcional (`foldSemi`), compensação de atraso do mic, 0,25 s de carência por nota.
- Tela principal: piano roll em canvas, botão ✋/▭ (`panMode`) alterna entre arrastar para mover a visão (tempo e altura; padrão em telas de toque) e arrastar para selecionar trecho (padrão com mouse; Shift inverte), pinça horizontal = zoom no tempo e vertical = zoom nas notas, monitor da voz ao vivo (`monTick`, `mon`) com o microfone ligado mesmo sem a música tocando (a nota sob a linha branca vira o alvo), loop com pausa e pontuação por passada, zoom em tempo e em notas, atalhos de teclado.
- Aquecimento: `genWarm()` gera notas (`mode` `listen`/`echo`) que rodam no mesmo motor, como um grupo `generated` em `parsed.groups`.
- O microfone é pedido sem cancelamento de eco, sem supressão de ruído e sem ganho automático.

## Próximos passos combinados (em ordem)
1. **Letra via MusicXML** (FEITO em parte: `src/musicxml.js` lê `.musicxml/.xml/.mxl`, letra numa faixa sob o piano roll com a sílaba atual destacada. Falta: `.mscz`, repetições/voltas, dinâmicas, MusicXML como entrada completa).
   Plano original: (`.musicxml` e `.mxl`, que é zip: usar `DecompressionStream('deflate-raw')`; considerar também `.mscz`). Mostrar a sílaba sob cada nota no piano roll e destacar a atual, como karaokê. O MusicXML pode substituir o MIDI como entrada (notas, tempo, letra e dinâmicas).
2. **Acompanhamento** (FEITO em parte: mixer com mudo/solo/volume/instrumento por faixa, barramento por faixa em `buses`, amostras de instrumentos reais (`playInst`, `loadInst`, `instBank`; carregadas na primeira vez que usadas); instrumento automático pelo programa GM do MIDI ou pelo nome da parte. Falta: bateria do MusicXML (notas `unpitched`), mixer ao vivo reagendando notas, salvar o mixer por música).
   Plano original: das outras faixas do MIDI: mini mixer com mudo, solo e volume por faixa. Só há amostras de piano, então sintetizar o resto de forma simples (pad/cordas, baixo, bateria por ruído filtrado).
3. (FEITO: `analyzeRef`/`drawRef` traçam o contorno de um áudio de referência com YIN sobre o piano roll, com deslocamento no tempo e opção de tocar o original; `startRec`/`showRec` gravam a passada com MediaRecorder e tocam de volta. Botão "Alinhar sozinho" (`autoAlign`) acha o deslocamento por busca. Falta: corrigir diferença de andamento (só há deslocamento fixo), voz original por música guardada, regravar só um trecho.)
   Plano original: Sobrepor o contorno da voz original (MP3 só com a voz) ao da pessoa; gravar a passada e ouvir de volta.
4. (FEITO: PWA na cópia hospedada — `build.py` gera `sw.js` (cache com versão = hash do HTML), `manifest.webmanifest` e `icon-*.png` na raiz a partir de `src/sw.template.js`, `src/manifest.webmanifest` e `assets/icon-*.png` (`tools/make_icons.py`); o HTML em `dist/` continua autocontido e só registra o service worker em http(s). Relatório para a professora na aba Registro: texto copiável/compartilhável e página HTML para baixar. Há um aviso "nova versão pronta, recarregar" (`#updBar`). Falta: relatório com gráfico, incluir a gravação.)
   Plano original: PWA (offline e instalável no celular) e relatório para a professora.
Se a professora tiver exercícios de aquecimento próprios, codificar em `EX`/`PRESETS`.
