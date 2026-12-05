# Vocal Pitch Trainer

Treinador de afinação vocal em **um único arquivo HTML**, sem dependências, pensado para teatro musical.
Carrega a melodia em MIDI ou MusicXML (`.musicxml`, `.xml`, `.mxl`; a letra aparece sob as notas), toca um piano de guia, escuta o microfone e mostra em tempo real se cada nota está afinada.
Tudo roda no navegador; nada é enviado a lugar nenhum. Interface em português e inglês, com notas em letras ou dó-ré-mi.

**Acompanhamento:** as outras faixas do arquivo tocam junto (piano e outros instrumentos reais: cordas, baixo, órgão, violão, violino, violoncelo, coro, metais, flauta e bateria, do soundfont livre MuseScore_General), com mixer de mudo, solo e volume por faixa.

**Navegação:** arraste para mover a visão em qualquer direção (botão ✋/▭ alterna com selecionar trecho), pinça para zoom. Com o microfone ligado, sua nota aparece ao vivo no piano roll mesmo com a música parada: deslize até uma nota, cante e veja o desvio.

**Voz original:** carregue um áudio só com a voz (MP3, WAV...) e o contorno de afinação dele aparece sobre o piano roll (linha laranja), com deslocamento no tempo. A passada pode ser gravada e ouvida de volta.

**Celular:** pelo link do GitHub Pages o app pode ser instalado ("Adicionar à tela inicial") e abre offline. Na aba Registro, "Relatório para a professora" gera um resumo para copiar, compartilhar ou baixar.

**Abas:** Músicas (piano roll, trechos, loop com pausa, transposição, zoom, atalhos) · Meu range · Aquecimento guiado · Registro de prática.

## Usar

**Online:** https://daniloxls.github.io/vocal-trainer/ (GitHub Pages serve o `index.html` da raiz, que é cópia do build).

Abra `dist/vocal-pitch-trainer.html` no Chrome ou no Edge. O microfone exige contexto seguro: `https://`, `http://localhost` ou, em muitos casos, o arquivo aberto direto.
Sem funcionar, sirva a pasta: `python3 -m http.server 8000` e abra `http://localhost:8000/dist/`.
Para o celular, publique via GitHub Pages (`https://` libera o microfone).

## Desenvolver

```
python3 build.py          # monta dist/vocal-pitch-trainer.html e copia para index.html
node tests/core.test.js   # testa o parser de MIDI
pip install playwright && playwright install chrome
python3 tests/make_c4.py  # gera o microfone falso (tom de Dó4)
python3 tests/e2e_tabs.py
python3 tests/e2e_shortcuts.py
python3 tests/e2e_pwa.py   # service worker, offline e relatório
```

Os testes abrem o Chrome com um microfone falso que canta sempre Dó4, então as pontuações de afinação ficam baixas de propósito; eles verificam o fluxo, não a voz.

## Estrutura

| Caminho | O que é |
|---|---|
| `src/trainer.template.html` | Interface, textos (PT/EN), todas as abas e a lógica de treino |
| `src/musicxml.js` | Leitor de MusicXML/MXL (notas, ligaduras, andamento, letra) |
| `src/core.js` | Parser de MIDI, `monophonize`, `pickDefault`, `noteAt`, detector de pitch YIN |
| `assets/piano.json` | 22 amostras de piano (MP3 em base64, afinadas) inseridas no HTML na montagem |
| `assets/instruments.json` | Amostras dos demais instrumentos (MP3 em base64, com loops sem emenda), geradas por `tools/make_instruments.py` |
| `assets/INSTRUMENTS-LICENSE.txt` | Licença MIT do MuseScore_General / FluidR3 |
| `assets/PIANO-LICENSE.txt` | Licença do soundfont (CC BY 3.0). Os créditos também aparecem na página |
| `tools/` | Scripts para regenerar as amostras a partir do `.sf2` (não incluído, 118 MB) |
| `build.py` | Junta template + core + piano num único HTML |
| `tests/` | Teste do parser e testes de ponta a ponta com Playwright |

O HTML em `dist/` e o `index.html` da raiz são gerados: edite sempre `src/` e rode `build.py`.
