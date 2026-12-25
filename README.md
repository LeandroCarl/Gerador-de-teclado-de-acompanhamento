# Gerador de Acompanhamento de Teclado

Projeto em Python para geração automática de acompanhamento musical a partir de melodias vocais. O sistema analisa uma gravação cantada, identifica suas notas, estima a sequência de acordes  a partir de uma tonalidade informada e gera um acompanhamento instrumental em MIDI.

A proposta é transformar uma melodia vocal em uma estrutura de acompanhamento musical, utilizando análise de áudio, reconhecimento harmônico e geração algorítmica de ritmos.

## Funcionalidades

- **Extração de melodia vocal:** identificação da frequência fundamental (F0) utilizando o algoritmo pYIN.
- **Análise harmônica:** extração de informações cromáticas da melodia para identificar possíveis acordes.
- **Reconhecimento de acordes:** utilização do algoritmo de Viterbi para selecionar sequências harmônicas considerando custos de emissão e transição entre acordes.
- **Geração de acompanhamento:** criação automática de acordes para teclado.
- **Variação rítmica:** adaptação da densidade do acompanhamento conforme a proporção de atividade vocal em cada compasso.
- **Voicings automáticos:** seleção de inversões de acordes para minimizar o movimento entre as vozes.
- **Geração de bateria:** criação de padrões rítmicos utilizando instrumentos General MIDI.
- **Exportação MIDI:** conversão dos eventos musicais em arquivos MIDI.
- **Renderização de áudio:** geração de arquivos WAV utilizando SoundFont e FluidSynth.
- **Mixagem:** possibilidade de combinar a gravação vocal original com o acompanhamento gerado.

## Arquitetura do projeto

O projeto está organizado em módulos, cada um responsável por uma etapa do processamento musical.

```text
src/
├── audio/
│   ├── pitch.py
│   └── chroma.py
│
├── harmony/
│   ├── harmony.py
│   ├── viterbi.py
│   └── evaluation.py
│
├── arranger/
│   ├── arranger.py
│   ├── drums.py
│   ├── meter.py
│   ├── rhythm.py
│   └── voicing.py
│
└── synth/
    ├── midi_renderer.py
    └── mixer.py

notebooks/
└── Exemplo_de_utilização.ipynb

tests/
```

### Descrição dos módulos

| Módulo                   | Responsabilidade                                                          |
| ------------------------ | ------------------------------------------------------------------------- |
| `audio/pitch.py`         | Extração de frequência fundamental e manipulação de áudio vocal.          |
| `audio/chroma.py`        | Extração de informações cromáticas por unidade musical.                   |
| `harmony/harmony.py`     | Construção de campos harmônicos e identificação de estruturas de acordes. |
| `harmony/viterbi.py`     | Seleção da sequência de acordes por programação dinâmica.                 |
| `harmony/evaluation.py`  | Avaliação dos resultados da análise harmônica.                            |
| `arranger/meter.py`      | Representação das fórmulas de compasso e cálculo de durações.             |
| `arranger/rhythm.py`     | Geração dos padrões rítmicos do teclado.                                  |
| `arranger/drums.py`      | Geração dos padrões de bateria.                                           |
| `arranger/voicing.py`    | Seleção de inversões e organização das vozes dos acordes.                 |
| `arranger/arranger.py`   | Integração dos padrões rítmicos e geração do arranjo completo.            |
| `synth/midi_renderer.py` | Exportação MIDI e renderização do acompanhamento em áudio.                |
| `synth/mixer.py`         | Combinação da voz original com o acompanhamento.                          |

## Métricas musicais

O projeto utiliza a classe `Meter` para representar as fórmulas de compasso e calcular a duração das unidades musicais.

Atualmente, o gerador de acompanhamento oferece suporte às seguintes métricas:

- **3/4:** compasso de três tempos.
- **4/4:** compasso de quatro tempos.
- **6/8:** compasso composto, organizado em dois grupos de três colcheias.

Os padrões de teclado e bateria são adaptados à métrica selecionada.

O BPM utilizado pelo projeto representa a quantidade de semínimas por minuto. Essa interpretação também é considerada nos cálculos de duração dos compassos.

## Estilos musicais

O gerador disponibiliza três estilos de acompanhamento:

- **Pop:** padrões com diferentes níveis de densidade rítmica, desde acordes sustentados até preenchimentos mais elaborados.
- **Bossa nova:** acompanhamento com baixo alternado e acordes sincopados.
- **Reggae:** acompanhamento com baixo espaçado e acordes curtos nos contratempos.

Os padrões são adaptados às métricas suportadas pelo gerador.

## Variação conforme a atividade vocal

O acompanhamento considera a proporção de atividade vocal em cada compasso, representada pelo parâmetro `razao_cantada`.

Esse valor permite variar a densidade do acompanhamento:

- **Estado 0:** baixa densidade, com notas mais longas e maior espaço para a voz.
- **Estado 1:** densidade média, com acordes em colcheias.
- **Estado 2:** densidade média/alta, com padrões de arpejo.
- **Estado 3:** alta densidade, com preenchimentos em registros mais agudos.

Dessa forma, o acompanhamento pode apresentar maior atividade nos momentos em que a voz deixa espaços na melodia.

## Instalação

Clone o repositório:

```bash
git clone https://github.com/LeandroCarl/Gerador-de-acompanhamento-de-teclado.git
```

Entre na pasta do projeto:

```bash
cd Gerador-de-acompanhamento-de-teclado
```

Instale as dependências:

```bash
pip install -r requirements.txt
```

Para a renderização de áudio, também é necessário configurar o FluidSynth e disponibilizar um arquivo SoundFont compatível.

## Fluxo de utilização

O processamento pode ser dividido nas seguintes etapas:

1. **Carregamento do áudio:** leitura da gravação vocal.
2. **Extração da melodia:** identificação das frequências fundamentais utilizando pYIN.
3. **Extração cromática:** análise das notas presentes em cada compasso, utilizada para identificar possíveis acordes. 
4. **Reconhecimento harmônico:** identificação da sequência de acordes utilizando o algoritmo de Viterbi.
5. **Geração do arranjo:** criação dos eventos de teclado e bateria conforme a métrica e o estilo selecionados.
6. **Exportação MIDI:** conversão dos eventos gerados em um arquivo MIDI.
7. **Renderização:** síntese do acompanhamento em áudio utilizando SoundFont.
8. **Mixagem:** combinação opcional do acompanhamento com a gravação vocal original.

## Exemplo de utilização

O projeto disponibiliza um notebook demonstrativo com o fluxo de processamento e geração do acompanhamento.

**Notebook:** [`notebooks/Exemplo_de_utilizacao.ipynb`](notebooks/Exemplo_de_utilizacao.ipynb)

O notebook apresenta as etapas de análise da melodia vocal, reconhecimento harmônico, configuração do arranjo e geração do acompanhamento.

Para executar os exemplos, é necessário configurar o caminho da gravação vocal e do arquivo SoundFont utilizado na renderização.

## Tecnologias utilizadas

- Python
- NumPy
- Pandas
- Librosa
- Scipy
- Matplotlib
- PrettyMIDI
- FluidSynth
- Soundfile
- IPython / Jupyter Notebook

## Objetivo do projeto

Este projeto explora a aplicação de técnicas de processamento digital de áudio, teoria musical e algoritmos de geração procedural para automatizar a criação de acompanhamentos instrumentais a partir de melodias vocais.

A organização modular separa as etapas de análise de áudio, reconhecimento harmônico, geração do acompanhamento e renderização. Essa estrutura facilita a manutenção do código e permite aprimorar cada etapa de forma localizada, diminuindo a necessidade de alterações nos demais módulos.
