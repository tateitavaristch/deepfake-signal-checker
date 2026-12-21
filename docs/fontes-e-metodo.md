# Fontes e método

## De onde vem o contexto (números citados no README)

Todos os números são de páginas públicas oficiais da Sumsub, citados com
atribuição, ano e link. Nenhum texto, gráfico ou imagem dos relatórios foi
copiado; nenhum material atrás de cadastro foi baixado. Ressalva
metodológica importante: os dados são da base de verificações da própria
Sumsub — não são estatísticas nacionais nem do mercado inteiro.

| Fato citado | Fonte pública |
|---|---|
| Deepfakes foram 7% das tentativas de fraude em 2024 e cresceram 4x de 2023 para 2024; América Latina e Caribe +255% em deepfake | Identity Fraud Report 2024 — https://sumsub.com/fraud-report-2024/ e resumo https://sumsub.com/blog/fraud-trends-sumsub-fraud-report/ |
| Deepfake = 11% da fraude de primeira parte em 2025; fraude sofisticada em múltiplas etapas subiu de 10% (2024) para 28% (2025) | Identity Fraud Report 2025–2026 — https://sumsub.com/fraud-report-2025/ e resumo https://sumsub.com/newsroom/sumsubs-annual-report-fraud-shifts-to-complex-multi-step-schemes-in-2025-agentic-ai-scams-poised-to-surge-in-2026/ |
| Brasil como ponto quente de deepfake: taxa 5x a dos EUA e 10x a da Alemanha no 1º trimestre de 2025; +700% de fraude com deepfake no mundo entre o 1º tri/2024 e o 1º tri/2025; 78% dos operadores de iGaming viram crescer documentos falsos gerados por IA | State of Identity Verification in the iGaming Industry 2025 — https://sumsub.com/igaming-report-2025/ e resumo https://sumsub.com/newsroom/four-in-five-igaming-operators-faced-increased-fraud-in-the-past-year-sumsub-global-report/ |
| Credenciais de conteúdo (Content Credentials) como histórico assinado de origem e edições | C2PA / Content Authenticity Initiative — https://c2pa.org/ |

> Nota de transcrição: se alguma URL acima não abrir, procure pelo título
> do relatório na página de guias e relatórios da Sumsub
> (https://sumsub.com/blog/guides-reports/). Os números devem ser
> reconferidos na fonte antes de qualquer uso fora deste portfólio.

## Método

1. **Inspeção da etiqueta do arquivo** (`inspect_media.py`, só biblioteca
   padrão): assinatura de formato, dimensões, EXIF mínimo (aparelho,
   software, datas), XMP mínimo (ferramenta criadora, data), textos
   embutidos em PNG, data de criação de MP4/MOV e presença de marcador
   C2PA. Nenhum pixel é analisado; nenhum áudio é ouvido.
2. **Contexto declarado** (JSON preenchido por quem recebeu a mídia):
   canal, pressão, recusa de interação ao vivo, incoerências observadas,
   confirmações já feitas. O programa pontua o que foi declarado e diz,
   em cada sinal, que a origem é declarada.
3. **Checklist pontuado** (`rules.py`): pesos heurísticos e públicos,
   com explicação e explicações legítimas possíveis por sinal. Sinais
   fracos e ubíquos em mídia real (sem C2PA, sem EXIF) valem poucos
   pontos de propósito.
4. **Saída**: pontuação 0–100 de *sinais que pedem verificação*, faixa,
   recomendação de verificação fora do canal e o relatório sinal a sinal
   em Markdown ou JSON.

## O que este método não faz

- Não detecta deepfake. Não há modelo de IA, não há análise facial, de
  voz ou de movimento, e nenhuma promessa de acerto.
- Não valida credencial C2PA: detecta a presença do marcador; assinatura,
  emissor e integridade exigem um validador C2PA dedicado.
- Não prova autenticidade: metadados são removíveis e editáveis, e
  deepfake moderno pode não deixar sinal algum neste checklist.
- Não gera mídia sintética, não ensina a burlar verificação de identidade
  ou prova de vida, e não usa rosto ou voz de pessoa real. Os exemplos
  são gradientes abstratos gerados por código e casos de contexto
  inventados.

A verificação que decide continua sendo humana e fora do canal: ligar
para o número conhecido, perguntar o que só a pessoa sabe, combinar uma
prova ao vivo — e nunca agir sob a urgência que o remetente impôs.
