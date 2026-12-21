"""Relatório da triagem em Markdown (JSON sai direto do motor)."""

from __future__ import annotations

from .engine import Assessment
from .inspect_media import MediaInfo


def render_markdown(
    assessment: Assessment,
    media: MediaInfo | None = None,
    title: str = "Triagem de sinais de mídia sintética",
) -> str:
    lines = [
        f"# {title}",
        "",
        "> **Sinal não é prova.** Esta é uma triagem de sinais para revisão "
        "humana: pontuação baixa não autentica a mídia e pontuação alta "
        "não prova que ela é deepfake. Nenhum modelo de IA analisou a "
        "imagem/áudio; foram lidos metadados, proveniência e o contexto "
        "declarado por quem recebeu a mídia.",
        "",
        f"**Pontuação de sinais: {assessment.score}/100 — {assessment.band}**",
        "",
        f"**Recomendação:** {assessment.recommendation}",
        "",
    ]

    if media is not None:
        lines += [
            "## O que a etiqueta do arquivo diz",
            "",
            f"- Arquivo: `{media.path}` ({media.size_bytes} bytes)",
            f"- Formato interno: {media.format}"
            + (
                f" — {media.width}x{media.height}"
                if media.width and media.height
                else ""
            ),
            f"- EXIF: {'sim' if media.has_exif else 'não'} · "
            f"XMP: {'sim' if media.has_xmp else 'não'} · "
            f"marcador C2PA: {'sim (não validado)' if media.has_c2pa_marker else 'não'}",
        ]
        if media.camera_make or media.camera_model:
            lines.append(
                f"- Aparelho declarado: {media.camera_make or ''} "
                f"{media.camera_model or ''}".rstrip()
            )
        if media.software:
            lines.append(f"- Software declarado: {media.software}")
        if media.capture_datetime:
            lines.append(f"- Data de captura (metadado): {media.capture_datetime}")
        if media.creation_datetime:
            lines.append(f"- Data de criação (metadado): {media.creation_datetime}")
        for note in media.notes:
            lines.append(f"- Nota: {note}")
        lines.append("")

    lines += ["## Sinais pontuados", ""]
    if not assessment.findings:
        lines += ["Nenhum sinal pontuado.", ""]
    for finding in assessment.findings:
        rule = finding.rule
        sign = f"+{rule.points}" if rule.points > 0 else str(rule.points)
        lines += [
            f"### {sign} · {rule.title}",
            "",
            f"- Categoria: {rule.category} · origem do sinal: {finding.origin}",
            f"- Evidência: {finding.evidence}",
            f"- Por que importa: {rule.explanation}",
            f"- Explicações legítimas possíveis: {rule.legitimate_explanations}",
            f"- Fonte: {rule.source}",
            "",
        ]

    if assessment.warnings:
        lines += ["## Avisos", ""]
        lines += [f"- {warning}" for warning in assessment.warnings]
        lines.append("")

    lines += [
        "## Limites desta triagem",
        "",
        "- Metadados podem ser removidos (plataformas fazem isso) e "
        "editados; ausência não prova falsidade e presença não prova "
        "autenticidade.",
        "- Deepfake moderno pode não deixar sinal visível nem metadado "
        "suspeito. A verificação que decide é fora do canal: ligar para o "
        "número conhecido, perguntar o que só a pessoa sabe, combinar "
        "prova ao vivo.",
        "- Sinais de contexto foram declarados por quem recebeu a mídia; "
        "o programa não viu a conversa nem analisou pixels/áudio.",
        "",
    ]
    return "\n".join(lines)
