"""Checklist de sinais de mídia sintética — regras, pesos e fontes.

Cada regra é um SINAL, nunca uma prova. Os pesos são heurísticos e
transparentes de propósito: qualquer pessoa pode lê-los, contestá-los e
recalibrá-los. Sinais fracos e comuns em mídia legítima (ausência de C2PA,
ausência de EXIF) valem poucos pontos exatamente porque a imensa maioria
das fotos e vídeos reais também não os tem.

Categorias:
- ``proveniencia``: o que a etiqueta do arquivo diz (ou não diz);
- ``consistencia``: incoerências entre metadados e o que foi declarado;
- ``contexto``: circunstâncias declaradas por quem recebeu a mídia
  (canal, pressão, recusa de interação ao vivo...). O programa não vê a
  conversa: quem preenche o checklist é a pessoa, e o relatório deixa
  isso explícito.
- ``atenuante``: sinais que reduzem a pontuação (proveniência presente,
  confirmação fora do canal...). Atenuante também não é prova.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Rule:
    id: str
    title: str
    category: str
    points: int  # negativo = atenuante
    explanation: str
    legitimate_explanations: str
    source: str


RULES: tuple[Rule, ...] = (
    Rule(
        id="software_gerador_declarado",
        title="Metadados declaram ferramenta geradora de mídia sintética",
        category="proveniencia",
        points=35,
        explanation=(
            "O campo de software/texto embutido cita uma ferramenta de "
            "geração por IA. É a declaração de origem mais forte que um "
            "arquivo pode trazer — mas continua sendo uma etiqueta, que "
            "pode ter sido editada."
        ),
        legitimate_explanations=(
            "Conteúdo sintético rotulado e legítimo (arte, publicidade, "
            "ilustração, sátira identificada) declara a ferramenta "
            "justamente por transparência. O problema é usar mídia "
            "sintética fingindo ser registro real."
        ),
        source="Prática de rotulagem de conteúdo sintético; ver docs/fontes-e-metodo.md",
    ),
    Rule(
        id="sem_credencial_c2pa",
        title="Sem credencial de conteúdo C2PA detectável",
        category="proveniencia",
        points=5,
        explanation=(
            "Não há marcador de proveniência C2PA (Content Credentials) "
            "no arquivo, ou seja, não existe histórico assinado de origem "
            "e edições para conferir."
        ),
        legitimate_explanations=(
            "É o caso da imensa maioria da mídia legítima: poucos "
            "aparelhos e plataformas emitem C2PA, e redes sociais e "
            "mensageiros removem metadados ao recomprimir. Ausência de "
            "C2PA, sozinha, não significa quase nada — por isso vale "
            "poucos pontos."
        ),
        source="C2PA / Content Authenticity Initiative (c2pa.org)",
    ),
    Rule(
        id="sem_metadados_origem",
        title="Sem metadados de origem (EXIF/XMP/textos embutidos)",
        category="proveniencia",
        points=8,
        explanation=(
            "O arquivo não traz EXIF, XMP nem textos embutidos: não dá "
            "para saber aparelho, software nem data de captura a partir "
            "dele."
        ),
        legitimate_explanations=(
            "WhatsApp, Instagram e afins apagam EXIF ao enviar; capturas "
            "de tela e downloads também nascem sem metadados. É comum em "
            "mídia real compartilhada."
        ),
        source="Comportamento público de plataformas de compartilhamento",
    ),
    Rule(
        id="extensao_incompativel",
        title="Extensão do arquivo não bate com o formato real",
        category="consistencia",
        points=12,
        explanation=(
            "A assinatura interna do arquivo indica um formato diferente "
            "do que a extensão anuncia (ex.: .jpg que por dentro é PNG). "
            "Alguém renomeou ou converteu o arquivo no caminho."
        ),
        legitimate_explanations=(
            "Conversões descuidadas e downloads de sites fazem isso sem "
            "má intenção. É sinal de manuseio, não de falsidade."
        ),
        source="Inspeção de assinatura de arquivo (magic bytes)",
    ),
    Rule(
        id="datas_inconsistentes",
        title="Data dos metadados incoerente com a data declarada",
        category="consistencia",
        points=18,
        explanation=(
            "A data de captura/criação gravada no arquivo diverge da "
            "data que acompanha a história (diferença maior que a "
            "tolerância) ou está no futuro. A linha do tempo não fecha."
        ),
        legitimate_explanations=(
            "Relógio do aparelho errado, fuso horário, arquivo antigo "
            "reenviado como se fosse recente por engano, edição posterior "
            "que atualiza a data."
        ),
        source="Comparação metadado × contexto declarado",
    ),
    Rule(
        id="dimensoes_incompativeis",
        title="Dimensões incoerentes com o aparelho/origem declarados",
        category="consistencia",
        points=10,
        explanation=(
            "Largura/altura do arquivo não combinam com o que foi "
            "declarado sobre a origem (ex.: 'foto do meu celular novo' "
            "com resolução típica de miniatura de rede social)."
        ),
        legitimate_explanations=(
            "Recortes, redimensionamentos para envio e capturas de tela "
            "mudam as dimensões de mídia real o tempo todo."
        ),
        source="Comparação metadado × contexto declarado",
    ),
    Rule(
        id="canal_nao_verificado",
        title="Chegou por canal/conta não verificados",
        category="contexto",
        points=15,
        explanation=(
            "A mídia veio de número, conta ou endereço que não é o "
            "habitual da pessoa alegada — padrão clássico de golpe de "
            "falso familiar/falso funcionário com voz ou vídeo clonados."
        ),
        legitimate_explanations=(
            "Troca de número, celular emprestado, conta nova legítima. "
            "Confirma-se ligando para o número antigo conhecido."
        ),
        source="Tipologias públicas de engenharia social (Sumsub, 2025–2026)",
    ),
    Rule(
        id="pressao_urgencia_sigilo",
        title="Pressão por urgência, sigilo ou dinheiro",
        category="contexto",
        points=20,
        explanation=(
            "Quem enviou pede ação imediata (transferência, código, "
            "senha), pede sigilo ('não conta para ninguém') ou impede "
            "conferência. A pressão é o motor do golpe: ela existe para "
            "não dar tempo de verificar."
        ),
        legitimate_explanations=(
            "Emergências reais existem. Mesmo assim, emergência real "
            "sobrevive a uma ligação de conferência de dois minutos — "
            "golpe, em geral, não."
        ),
        source="Tipologias públicas de engenharia social (Sumsub, 2025–2026)",
    ),
    Rule(
        id="recusa_interacao_ao_vivo",
        title="Recusa interação ao vivo ou prova combinada",
        category="contexto",
        points=15,
        explanation=(
            "A pessoa alegada não aceita chamada ao vivo, não responde a "
            "uma pergunta que só ela saberia ou não faz um gesto/palavra "
            "combinados na hora. Mídia gravada/gerada não improvisa."
        ),
        legitimate_explanations=(
            "Conexão ruim, vergonha de câmera, ambiente de trabalho, "
            "problema no aparelho. Por isso é sinal, não prova — e a "
            "pergunta combinada pode ser por texto ou voz."
        ),
        source="Boas práticas defensivas de verificação fora do canal",
    ),
    Rule(
        id="incoerencia_contexto_declarada",
        title="Incoerência de contexto observada (lugar, hora, roupa, fundo)",
        category="contexto",
        points=12,
        explanation=(
            "Quem recebeu notou algo que não fecha: fundo de outro "
            "lugar, luz incompatível com o horário alegado, roupa de "
            "outra estação, objetos que a pessoa não tem."
        ),
        legitimate_explanations=(
            "Foto/vídeo antigos reaproveitados, viagem não mencionada, "
            "filtro de aplicativo. Observação humana erra — registre o "
            "que foi visto, não a conclusão."
        ),
        source="Checklist humano declarado; o programa não analisa a cena",
    ),
    Rule(
        id="artefatos_visuais_declarados",
        title="Artefatos visuais observados por quem viu (mãos, dentes, bordas)",
        category="contexto",
        points=10,
        explanation=(
            "Observação humana de sinais clássicos descritos na "
            "literatura defensiva: mãos/dedos deformados, dentes e "
            "orelhas estranhos, bordas do rosto tremendo, texto ilegível "
            "ao fundo, piscadas anormais."
        ),
        legitimate_explanations=(
            "Compressão forte, câmera ruim e movimento geram artefatos "
            "em vídeo real; e deepfakes modernos podem não deixar "
            "artefato visível nenhum. Ausência de artefato não libera, "
            "presença não condena."
        ),
        source="Literatura defensiva pública sobre sinais visuais",
    ),
    Rule(
        id="dessincronia_audio_visual_declarada",
        title="Dessincronia áudio × lábios observada",
        category="contexto",
        points=12,
        explanation=(
            "A voz não acompanha o movimento da boca, ou o timbre soa "
            "plano/metálico para quem conhece a pessoa. Clonagem de voz "
            "e dublagem sintética costumam falhar aqui."
        ),
        legitimate_explanations=(
            "Chamada com atraso de rede dessincroniza áudio e vídeo "
            "reais com frequência; microfone ruim achata a voz."
        ),
        source="Checklist humano declarado; o programa não analisa áudio",
    ),
    Rule(
        id="sem_arquivo_original",
        title="Só existe cópia encaminhada/recomprimida, sem original",
        category="contexto",
        points=8,
        explanation=(
            "Ninguém tem o arquivo original: só a versão que passou por "
            "mensageiro/rede social, já sem metadados e recomprimida. "
            "Sem original, a proveniência fica inconferível."
        ),
        legitimate_explanations=(
            "É o destino normal de quase tudo que circula. Vale poucos "
            "pontos e serve mais como lembrete de pedir o original."
        ),
        source="Prática de preservação de evidência digital",
    ),
    Rule(
        id="identidade_publica_alegada",
        title="Alega ser figura pública/autoridade pedindo algo",
        category="contexto",
        points=12,
        explanation=(
            "A mídia se apresenta como celebridade, político, executivo "
            "ou autoridade e pede investimento, doação, clique ou dado. "
            "É o formato mais explorado por deepfake em golpes de "
            "investimento e falso endosso."
        ),
        legitimate_explanations=(
            "Campanhas oficiais existem — e podem ser conferidas no "
            "canal oficial da pessoa/instituição, nunca pelo link que "
            "veio junto da mídia."
        ),
        source="Relatórios públicos Sumsub 2024 e 2025–2026 (deepfake)",
    ),
    # --- Atenuantes (pontos negativos) -------------------------------------
    Rule(
        id="c2pa_presente",
        title="Credencial C2PA presente (a validar)",
        category="atenuante",
        points=-15,
        explanation=(
            "Há marcador de Content Credentials: existe um histórico de "
            "origem/edições assinado para conferir num validador C2PA. "
            "Este programa detecta a presença; não valida assinatura "
            "nem emissor."
        ),
        legitimate_explanations=(
            "Credencial presente também pode acompanhar mídia sintética "
            "rotulada — o que é bom: ela diz a verdade sobre a origem. "
            "Leia o que a credencial declara antes de concluir."
        ),
        source="C2PA / Content Authenticity Initiative (c2pa.org)",
    ),
    Rule(
        id="metadados_coerentes",
        title="Metadados de origem presentes e coerentes",
        category="atenuante",
        points=-10,
        explanation=(
            "EXIF/XMP presentes, com aparelho/software e datas que "
            "combinam com a história declarada."
        ),
        legitimate_explanations=(
            "Metadados são editáveis com ferramentas comuns; coerência "
            "reduz a suspeita, não a elimina."
        ),
        source="Inspeção de metadados deste programa",
    ),
    Rule(
        id="confirmado_fora_do_canal",
        title="Confirmado fora do canal (ligação/número conhecido)",
        category="atenuante",
        points=-25,
        explanation=(
            "A pessoa alegada confirmou, por um canal independente e já "
            "conhecido (número antigo, pessoalmente, canal oficial), que "
            "enviou a mídia e que o pedido é dela."
        ),
        legitimate_explanations=(
            "É a verificação mais forte deste checklist — e mesmo ela "
            "depende de o canal de conferência ser realmente o da "
            "pessoa, não outro número fornecido pelo remetente."
        ),
        source="Boas práticas defensivas de verificação fora do canal",
    ),
    Rule(
        id="interacao_ao_vivo_ok",
        title="Interação ao vivo com prova combinada funcionou",
        category="atenuante",
        points=-20,
        explanation=(
            "Chamada ao vivo em que a pessoa respondeu na hora a "
            "pergunta/gesto combinados, sem cortes nem evasivas."
        ),
        legitimate_explanations=(
            "Deepfake em tempo real existe, embora seja bem mais caro e "
            "raro que mídia gravada. Combine com confirmação fora do "
            "canal quando houver dinheiro envolvido."
        ),
        source="Boas práticas defensivas de verificação fora do canal",
    ),
)

RULES_BY_ID: dict[str, Rule] = {rule.id: rule for rule in RULES}

# Sinais que o programa deriva sozinho do arquivo; os demais vêm do
# contexto declarado por quem recebeu a mídia.
AUTOMATIC_SIGNALS = frozenset(
    {
        "software_gerador_declarado",
        "sem_credencial_c2pa",
        "sem_metadados_origem",
        "extensao_incompativel",
        "datas_inconsistentes",
        "dimensoes_incompativeis",
        "c2pa_presente",
        "metadados_coerentes",
    }
)

CONTEXT_SIGNALS = frozenset(
    rule.id for rule in RULES if rule.id not in AUTOMATIC_SIGNALS
)
