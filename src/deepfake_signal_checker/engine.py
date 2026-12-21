"""Motor do checklist: junta sinais automáticos e declarados e pontua.

O resultado é uma triagem para revisão humana — "quantos sinais pedem
verificação adicional" — e nunca um veredito sobre a mídia ser ou não
deepfake. Pontuação baixa não prova autenticidade; pontuação alta não
prova falsidade.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone

from .inspect_media import MediaInfo
from .rules import CONTEXT_SIGNALS, RULES_BY_ID, Rule

DATE_TOLERANCE_DAYS = 2


@dataclass
class Finding:
    rule: Rule
    evidence: str
    origin: str  # "arquivo" (automático) ou "declarado" (contexto humano)


@dataclass
class Assessment:
    score: int
    band: str
    recommendation: str
    findings: list[Finding] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "score": self.score,
            "band": self.band,
            "recommendation": self.recommendation,
            "findings": [
                {
                    "rule_id": f.rule.id,
                    "title": f.rule.title,
                    "category": f.rule.category,
                    "points": f.rule.points,
                    "evidence": f.evidence,
                    "origin": f.origin,
                    "explanation": f.rule.explanation,
                    "legitimate_explanations": f.rule.legitimate_explanations,
                    "source": f.rule.source,
                }
                for f in self.findings
            ],
            "warnings": list(self.warnings),
            "disclaimer": (
                "Triagem de sinais para revisão humana. Sinal não é prova: "
                "pontuação baixa não autentica a mídia e pontuação alta "
                "não prova que ela é sintética."
            ),
        }


def _band(score: int) -> tuple[str, str]:
    if score < 15:
        return (
            "poucos sinais",
            "Nenhum sinal relevante além dos fracos e comuns. Mesmo assim, "
            "antes de enviar dinheiro, código ou dado sensível, confirme "
            "fora do canal — é barato e resolve o que metadado não resolve.",
        )
    if score < 40:
        return (
            "atenção",
            "Há sinais que merecem conferência: peça o arquivo original, "
            "faça uma pergunta que só a pessoa saberia e confirme por um "
            "canal já conhecido antes de agir.",
        )
    if score < 70:
        return (
            "vários sinais — verificar antes de agir",
            "Não transfira dinheiro, não passe código nem clique em link "
            "que veio com a mídia. Ligue para o número/canal conhecido da "
            "pessoa alegada e combine uma prova ao vivo.",
        )
    return (
        "muitos sinais — tratar como suspeito até prova fora do canal",
        "Pause qualquer ação pedida pela mídia. Verifique fora do canal "
        "(número antigo, canal oficial, pessoalmente) e, se houver pedido "
        "de dinheiro ou dado, considere registrar a tentativa no banco/"
        "plataforma e, conforme o caso, em boletim de ocorrência.",
    )


def assess(
    media: MediaInfo | None = None,
    context: dict | None = None,
) -> Assessment:
    """Pontua o checklist.

    ``media``: resultado de :func:`inspect_media.inspect_file` (opcional;
    sem arquivo, só o contexto declarado é pontuado).
    ``context``: dicionário do caso declarado, com chaves como
    ``data_declarada`` (ISO), ``largura_declarada``/``altura_declarada`` e
    booleanos com os ids dos sinais de contexto (ver ``rules.py``).
    """
    context = context or {}
    findings: list[Finding] = []
    warnings: list[str] = []

    def add(rule_id: str, evidence: str, origin: str) -> None:
        findings.append(Finding(RULES_BY_ID[rule_id], evidence, origin))

    if media is not None:
        _automatic_signals(media, context, add)
    else:
        warnings.append(
            "Nenhum arquivo inspecionado: pontuação só do contexto "
            "declarado. Sinais de proveniência/metadados não entraram."
        )

    for key, value in context.items():
        if key in CONTEXT_SIGNALS:
            if value is True:
                add(key, "Declarado por quem recebeu a mídia.", "declarado")
            elif value not in (False, None):
                warnings.append(
                    f"Sinal de contexto '{key}' ignorado: esperava "
                    f"true/false, veio {value!r}."
                )
        elif key not in ("data_declarada", "largura_declarada",
                         "altura_declarada", "descricao", "id"):
            warnings.append(f"Chave de contexto desconhecida ignorada: '{key}'.")

    raw = sum(f.rule.points for f in findings)
    score = max(0, min(100, raw))
    band, recommendation = _band(score)
    findings.sort(key=lambda f: -f.rule.points)
    return Assessment(
        score=score,
        band=band,
        recommendation=recommendation,
        findings=findings,
        warnings=warnings,
    )


def _automatic_signals(media: MediaInfo, context: dict, add) -> None:
    if media.generator_markers_found:
        add(
            "software_gerador_declarado",
            "Marcador(es) nos metadados: "
            + ", ".join(media.generator_markers_found)
            + (f" (software: {media.software})" if media.software else ""),
            "arquivo",
        )
    if media.has_c2pa_marker:
        add("c2pa_presente", "Marcador C2PA encontrado no arquivo.", "arquivo")
    else:
        add(
            "sem_credencial_c2pa",
            "Nenhum marcador C2PA encontrado no arquivo.",
            "arquivo",
        )
    if not media.has_origin_metadata:
        add(
            "sem_metadados_origem",
            "Sem EXIF, XMP ou textos embutidos legíveis.",
            "arquivo",
        )
    if media.extension_matches is False:
        add(
            "extensao_incompativel",
            f"Extensão '{media.extension}' mas o formato interno é "
            f"'{media.format}'.",
            "arquivo",
        )

    date_problem = _date_inconsistency(media, context)
    if date_problem:
        add("datas_inconsistentes", date_problem, "arquivo")

    declared_w = context.get("largura_declarada")
    declared_h = context.get("altura_declarada")
    if (
        isinstance(declared_w, int)
        and isinstance(declared_h, int)
        and media.width
        and media.height
        and (declared_w, declared_h) != (media.width, media.height)
    ):
        add(
            "dimensoes_incompativeis",
            f"Arquivo tem {media.width}x{media.height}; declarado era "
            f"{declared_w}x{declared_h}.",
            "arquivo",
        )

    if (
        media.has_origin_metadata
        and not media.generator_markers_found
        and not date_problem
        and media.extension_matches is not False
    ):
        add(
            "metadados_coerentes",
            "Metadados presentes"
            + (
                f" (aparelho: {media.camera_make or ''} "
                f"{media.camera_model or ''})".rstrip()
                if (media.camera_make or media.camera_model)
                else ""
            )
            + (
                f"; data de captura {media.capture_datetime}"
                if media.capture_datetime
                else ""
            )
            + ".",
            "arquivo",
        )


def _date_inconsistency(media: MediaInfo, context: dict) -> str | None:
    file_date = _parse_iso(media.capture_datetime or media.creation_datetime)
    if file_date is None:
        return None
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    if file_date.replace(tzinfo=None) > now:
        return (
            f"Data gravada no arquivo ({file_date.date().isoformat()}) "
            "está no futuro."
        )
    declared = _parse_iso(context.get("data_declarada"))
    if declared is None:
        return None
    diff_days = abs(
        (file_date.replace(tzinfo=None) - declared.replace(tzinfo=None)).days
    )
    if diff_days > DATE_TOLERANCE_DAYS:
        return (
            f"Data do arquivo {file_date.date().isoformat()} difere "
            f"{diff_days} dias da data declarada "
            f"{declared.date().isoformat()} (tolerância: "
            f"{DATE_TOLERANCE_DAYS} dias)."
        )
    return None


def _parse_iso(value) -> datetime | None:
    if not isinstance(value, str) or not value.strip():
        return None
    text = value.strip().replace("Z", "+00:00")
    try:
        return datetime.fromisoformat(text)
    except ValueError:
        try:
            return datetime.strptime(text, "%Y-%m-%d")
        except ValueError:
            return None
