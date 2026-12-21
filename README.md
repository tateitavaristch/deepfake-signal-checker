# Deepfake Signal Checker — triagem de sinais de mídia sintética

Verificador defensivo de **sinais** de mídia sintética/deepfake a partir de
metadados, proveniência e contexto declarado — com checklist pontuado e
explicação sinal a sinal. Ele lê a "etiqueta" do arquivo (formato, EXIF,
XMP, textos embutidos, marcador de credencial C2PA, datas) e junta o que
quem recebeu a mídia observou (canal, pressão, recusa de chamada ao vivo,
incoerências). **Não usa modelo de IA, não analisa pixels nem áudio e não
promete detectar deepfake**: o resultado é uma triagem para revisão humana,
em que cada ponto vem com a evidência, o porquê e as explicações legítimas
possíveis. Sinal não é prova.

> **English summary:** A defensive deepfake *signal* triage tool. It reads
> file metadata and provenance (format signature, EXIF, XMP, embedded
> text, C2PA Content Credentials marker, dates) and combines it with the
> context declared by whoever received the media (unverified channel,
> urgency/secrecy pressure, refusal of live interaction, observed
> inconsistencies) into an explainable, scored checklist. No AI model, no
> pixel/audio analysis, no detection promises: weak signals that are
> common in legitimate media (missing C2PA, missing EXIF) carry few
> points on purpose, and every finding ships with legitimate alternative
> explanations. Standard library only; synthetic examples only.

## O contexto: o que as fontes públicas mostram

A Sumsub é uma empresa que verifica identidade para outras empresas: quando
um aplicativo pede foto do documento e selfie para abrir conta, é uma
empresa como ela que confere se o documento é verdadeiro, se o rosto bate
e se a pessoa está viva. Como ela faz milhões dessas verificações, ela
enxerga de dentro como os fraudadores atacam — e publica relatórios
anuais com o que viu. O fio que interessa aqui é o deepfake:

- **2024: deepfake vira item de prateleira.** Deepfakes foram 7% das
  tentativas de fraude de identidade e os detectados cresceram 4x em um
  ano; na América Latina e Caribe, o crescimento foi de 255%
  (Identity Fraud Report 2024).
- **2025: deepfake entra no ataque combinado.** Ele responde por 11% da
  fraude de primeira parte (quando quem se verifica é o próprio
  fraudador) e faz parte dos ataques em múltiplas etapas — identidade
  sintética + deepfake + engenharia social — que saltaram de 10% para
  28% de toda a fraude de identidade (Identity Fraud Report 2025–2026).
- **Brasil é ponto quente.** No 1º trimestre de 2025, a taxa brasileira de
  fraude com deepfake foi 5x a dos EUA e 10x a da Alemanha; no mundo, a
  fraude com deepfake cresceu 700% entre o 1º tri/2024 e o 1º tri/2025,
  e 78% dos operadores de iGaming viram crescer os documentos falsos
  gerados por IA (relatório de iGaming 2025).
- **A resposta defensiva que está nascendo é proveniência, não
  adivinhação.** As credenciais de conteúdo C2PA (Content Credentials)
  embutem no arquivo um histórico assinado de origem e edições: em vez de
  perguntar "isto parece falso?", pergunta-se "de onde isto veio e o que
  foi feito com ele?".

Ressalva de método: os números acima são da base de verificações da
própria Sumsub, citados de páginas públicas com atribuição e link — não
são estatísticas nacionais nem do mercado inteiro. Fontes, URLs e método
completos em [docs/fontes-e-metodo.md](docs/fontes-e-metodo.md).

Fora do mundo do KYC, o mesmo deepfake aparece no golpe cotidiano: o
"filho" que trocou de número e pede transferência urgente, a celebridade
que "indica" um investimento, o "funcionário do banco" em vídeo. Nesses
casos, quem recebe não tem laboratório forense — tem o arquivo, a
conversa e poucos minutos sob pressão. É para esse momento que este
checklist foi desenhado.

## O que este repositório faz com isso

Transforma a pergunta "isto é deepfake?" — que nenhuma ferramenta honesta
responde sozinha — em três perguntas conferíveis:

1. **O que a etiqueta do arquivo diz?** Formato real × extensão,
   dimensões, EXIF (aparelho, software, data de captura), XMP, textos
   embutidos, data de criação de vídeo e presença de marcador C2PA.
   Software gerador declarado nos metadados é o sinal de proveniência
   mais forte; ausência de C2PA/EXIF é sinal fraco, porque quase toda
   mídia legítima compartilhada também não os tem.
2. **A etiqueta combina com a história?** Data do arquivo × data
   declarada, dimensões × origem declarada.
3. **O contexto combina com golpe?** Canal não verificado, pressão por
   urgência/sigilo/dinheiro, recusa de interação ao vivo, incoerências
   observadas, artefatos visuais e dessincronia notados por quem viu,
   identidade pública alegada — declarados por quem recebeu, com a origem
   de cada sinal explícita no relatório.

Cada sinal tem peso público, explicação e **explicações legítimas
possíveis**. Atenuantes (C2PA presente, metadados coerentes, confirmação
fora do canal, prova ao vivo que funcionou) reduzem a pontuação. A saída
é uma pontuação de 0–100 de *sinais que pedem verificação*, uma faixa e
uma recomendação prática — nunca um veredito.

## Como usar

Requer Python 3.10+; nenhuma dependência além da biblioteca padrão.

```bash
# Inspecionar um arquivo
PYTHONPATH=src python -m deepfake_signal_checker check foto.jpg

# Arquivo + contexto declarado (JSON), saída em JSON
PYTHONPATH=src python -m deepfake_signal_checker check video.mp4 \
    --contexto examples/caso-falso-familiar.json --format json

# Só o contexto, sem arquivo (ex.: áudio recebido no mensageiro)
PYTHONPATH=src python -m deepfake_signal_checker check \
    --contexto examples/caso-falso-investimento.json

# Ver o checklist inteiro, com pesos
PYTHONPATH=src python -m deepfake_signal_checker rules

# Gerar as imagens de exemplo sintéticas e testá-las
python examples/generate_examples.py /tmp/exemplos
PYTHONPATH=src python -m deepfake_signal_checker check /tmp/exemplos/sintetica-rotulada.png

# Testes
PYTHONPATH=src python -m unittest discover -s tests -v
```

O contexto declarado é um JSON simples: booleanos com os ids dos sinais
de contexto (veja `rules`) e, opcionalmente, `data_declarada`,
`largura_declarada` e `altura_declarada` para as conferências de
consistência. Os três casos em `examples/` são inventados.

## O checklist (resumo)

| Pontos | Sinal | Categoria |
|---:|---|---|
| +35 | Metadados declaram ferramenta geradora de mídia sintética | proveniência |
| +20 | Pressão por urgência, sigilo ou dinheiro | contexto |
| +18 | Data dos metadados incoerente com a data declarada | consistência |
| +15 | Chegou por canal/conta não verificados | contexto |
| +15 | Recusa interação ao vivo ou prova combinada | contexto |
| +12 | Extensão não bate com o formato real | consistência |
| +12 | Incoerência de contexto observada (lugar, hora, roupa, fundo) | contexto |
| +12 | Dessincronia áudio × lábios observada | contexto |
| +12 | Alega ser figura pública/autoridade pedindo algo | contexto |
| +10 | Dimensões incoerentes com a origem declarada | consistência |
| +10 | Artefatos visuais observados (mãos, dentes, bordas) | contexto |
| +8 | Sem metadados de origem (EXIF/XMP/textos) | proveniência |
| +8 | Só cópia encaminhada/recomprimida, sem original | contexto |
| +5 | Sem credencial de conteúdo C2PA detectável | proveniência |
| −25 | Confirmado fora do canal (ligação/número conhecido) | atenuante |
| −20 | Interação ao vivo com prova combinada funcionou | atenuante |
| −15 | Credencial C2PA presente (a validar) | atenuante |
| −10 | Metadados de origem presentes e coerentes | atenuante |

Faixas: **poucos sinais** (<15) · **atenção** (15–39) · **vários sinais —
verificar antes de agir** (40–69) · **muitos sinais — tratar como suspeito
até prova fora do canal** (70+). Os pesos são heurísticos e transparentes
de propósito: leia, conteste, recalibre em `src/deepfake_signal_checker/rules.py`.

## Glossário curto

- **Deepfake** — mídia (rosto, voz, vídeo) gerada ou alterada por IA para
  parecer uma pessoa real. Nos relatórios da Sumsub, é 11% da fraude de
  primeira parte em 2025.
- **Mídia sintética** — termo guarda-chuva: qualquer imagem, áudio ou
  vídeo gerado por IA, seja golpe, seja arte rotulada. Sintético não é
  sinônimo de fraudulento; o problema é fingir ser registro real.
- **Proveniência** — o histórico de origem e edições de um arquivo: quem
  capturou/gerou, com o quê, quando, e o que foi alterado depois.
- **C2PA / Content Credentials** — padrão aberto que embute esse
  histórico de forma assinada no arquivo. Presença da credencial permite
  conferir a história; ausência é o normal na mídia de hoje e não prova
  nada sozinha.
- **EXIF / XMP** — metadados clássicos de foto: aparelho, software, data
  de captura (EXIF) e ferramenta criadora, datas e autor (XMP). Plataformas
  de compartilhamento costumam apagá-los; editores comuns permitem
  alterá-los. Etiqueta, não certidão.
- **Fraude de primeira × terceira parte** — na primeira, quem se verifica
  é o próprio fraudador (identidade sintética, deepfake); na terceira, um
  atacante externo se passa por uma vítima real (roubo de identidade,
  tomada de conta).
- **Verificação fora do canal** — confirmar por um caminho independente
  do que trouxe a mídia: ligar para o número antigo conhecido, abrir o
  canal oficial por conta própria, perguntar o que só a pessoa sabe.
  É a verificação que decide; este programa só organiza os sinais.
- **Sinal × prova** — sinal muda a probabilidade e pede conferência;
  prova encerra a questão. Tudo neste repositório é sinal.

## Limites (leia antes de confiar)

- **Sinal não é prova.** Pontuação alta não prova que a mídia é deepfake;
  pontuação baixa não prova que ela é autêntica. A saída é triagem para
  revisão humana.
- **Sem promessa de detecção.** Não há modelo de IA aqui — e mesmo
  detectores comerciais erram, sobretudo com mídia recomprimida e
  deepfakes novos. Deepfake moderno pode não deixar sinal visível nem
  metadado suspeito.
- **Metadados são frágeis.** São removidos por mensageiros e redes
  sociais e editáveis com ferramentas comuns. Ausência de EXIF/C2PA é o
  estado normal da mídia legítima compartilhada — por isso vale poucos
  pontos.
- **C2PA aqui é só presença.** Este programa detecta o marcador da
  credencial; não valida assinatura, emissor nem integridade. Para isso,
  use um validador C2PA dedicado — e leia o que a credencial declara,
  porque ela também acompanha mídia sintética rotulada (o que é bom).
- **Contexto é declarado.** Sinais de conversa e observação visual vêm de
  quem recebeu a mídia; o programa não vê a conversa, não ouve o áudio e
  não analisa pixels. Observação humana erra nos dois sentidos.
- **Defensivo apenas.** Nada aqui gera deepfake, clona voz, forja
  credencial ou ensina a burlar verificação de identidade/prova de vida.
  Exemplos são gradientes abstratos gerados por código e casos inventados;
  nenhum rosto ou voz de pessoa real.
- **Antes de dinheiro, código ou dado sensível, verifique fora do
  canal** — independentemente da pontuação. Urgência imposta pelo
  remetente é, ela mesma, o sinal mais importante deste checklist.

## Estrutura

```
src/deepfake_signal_checker/
  inspect_media.py  # etiqueta do arquivo: JPEG/PNG/WebP/MP4, EXIF/XMP, C2PA
  rules.py          # checklist: pesos, explicações, fontes
  engine.py         # junta sinais automáticos + declarados e pontua
  report.py         # relatório Markdown sinal a sinal
  cli.py            # check / rules
examples/           # 3 casos de contexto inventados + gerador de PNGs sintéticos
docs/fontes-e-metodo.md
tests/              # unittest, só dados sintéticos
```

## Licença

MIT — veja [LICENSE](LICENSE). Os fatos e números citados pertencem às
fontes indicadas (Sumsub, C2PA) e foram obtidos de páginas públicas; este
repositório não é afiliado a nenhuma delas.
