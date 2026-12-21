"""Gera imagens de exemplo 100% sintéticas (sem rosto, sem pessoa real).

Uso:  python examples/generate_examples.py [pasta-de-saida]

Cria três PNGs de gradiente para exercitar a inspeção de metadados:
1. ``sintetica-rotulada.png`` — declara nos metadados que é sintética;
2. ``sintetica-sem-metadados.png`` — nenhum metadado de origem;
3. ``sintetica-com-software.png`` — declara um software de edição comum.

São desenhos abstratos gerados por código, não mídia de pessoa alguma.
"""

from __future__ import annotations

import struct
import sys
import zlib
from pathlib import Path


def _chunk(chunk_type: bytes, data: bytes) -> bytes:
    return (
        struct.pack(">I", len(data))
        + chunk_type
        + data
        + struct.pack(">I", zlib.crc32(chunk_type + data) & 0xFFFFFFFF)
    )


def make_png(width: int, height: int, texts: dict[str, str]) -> bytes:
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    raw = b""
    for y in range(height):
        raw += b"\x00"  # filtro: nenhum
        for x in range(width):
            raw += bytes(
                (
                    (x * 255) // max(width - 1, 1),
                    (y * 255) // max(height - 1, 1),
                    128,
                )
            )
    parts = [b"\x89PNG\r\n\x1a\n", _chunk(b"IHDR", ihdr)]
    for keyword, value in texts.items():
        parts.append(
            _chunk(b"tEXt", keyword.encode("latin-1") + b"\x00" + value.encode("latin-1"))
        )
    parts.append(_chunk(b"IDAT", zlib.compress(raw)))
    parts.append(_chunk(b"IEND", b""))
    return b"".join(parts)


EXAMPLES = {
    "sintetica-rotulada.png": {
        "Software": "Stable Diffusion (exemplo sintetico rotulado)",
        "Description": "Gradiente abstrato gerado por codigo para teste",
    },
    "sintetica-sem-metadados.png": {},
    "sintetica-com-software.png": {
        "Software": "Editor de imagens comum (exemplo sintetico)",
    },
}


def main() -> int:
    out_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, texts in EXAMPLES.items():
        path = out_dir / name
        path.write_bytes(make_png(64, 48, texts))
        print(f"gerado: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
