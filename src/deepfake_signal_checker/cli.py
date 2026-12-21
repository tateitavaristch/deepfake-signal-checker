"""CLI do deepfake-signal-checker.

Uso:
    deepfake-signal-checker check foto.jpg
    deepfake-signal-checker check video.mp4 --contexto contexto.json
    deepfake-signal-checker check --contexto caso.json --format json
    deepfake-signal-checker rules
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .engine import assess
from .inspect_media import inspect_file
from .report import render_markdown
from .rules import RULES


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="deepfake-signal-checker",
        description=(
            "Triagem defensiva de SINAIS de mídia sintética a partir de "
            "metadados, proveniência (C2PA) e contexto declarado. "
            "Sinal não é prova; não promete detecção."
        ),
    )
    sub = parser.add_subparsers(dest="command", required=True)

    check = sub.add_parser(
        "check", help="Inspeciona um arquivo e/ou um contexto declarado"
    )
    check.add_argument(
        "arquivo",
        nargs="?",
        help="Imagem/vídeo a inspecionar (JPEG, PNG, WebP, MP4/MOV)",
    )
    check.add_argument(
        "--contexto",
        help="JSON com o contexto declarado (ver examples/)",
    )
    check.add_argument(
        "--format",
        choices=("md", "json"),
        default="md",
        help="Formato de saída (padrão: md)",
    )

    sub.add_parser("rules", help="Lista o checklist de sinais e pesos")

    args = parser.parse_args(argv)

    if args.command == "rules":
        for rule in RULES:
            sign = f"+{rule.points}" if rule.points > 0 else str(rule.points)
            print(f"{sign:>4}  [{rule.category}] {rule.id} — {rule.title}")
        return 0

    if not args.arquivo and not args.contexto:
        parser.error("informe um arquivo, um --contexto, ou os dois")

    context: dict = {}
    if args.contexto:
        try:
            context = json.loads(Path(args.contexto).read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            print(f"Erro ao ler o contexto: {exc}", file=sys.stderr)
            return 2
        if not isinstance(context, dict):
            print("Erro: o contexto precisa ser um objeto JSON.", file=sys.stderr)
            return 2

    media = None
    if args.arquivo:
        try:
            media = inspect_file(args.arquivo)
        except OSError as exc:
            print(f"Erro ao ler o arquivo: {exc}", file=sys.stderr)
            return 2

    assessment = assess(media=media, context=context)

    if args.format == "json":
        payload = assessment.to_dict()
        if media is not None:
            payload["media"] = media.to_dict()
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        title = context.get("descricao") or "Triagem de sinais de mídia sintética"
        print(render_markdown(assessment, media=media, title=str(title)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
