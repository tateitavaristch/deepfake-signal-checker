"""Inspeção de metadados e proveniência de arquivos de mídia.

Somente biblioteca padrão. Este módulo NÃO analisa pixels, NÃO usa modelo
de IA e NÃO detecta deepfake: ele lê a "etiqueta" do arquivo (formato,
dimensões, EXIF, XMP, textos embutidos, marcadores de proveniência C2PA)
para alimentar um checklist de sinais explicável.

Formatos lidos: JPEG, PNG, WebP e MP4/MOV (caixas de topo e data de
criação). Qualquer outro formato é reportado como desconhecido, sem erro.
"""

from __future__ import annotations

import re
import struct
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path

# Nomes de ferramentas geradoras que, quando aparecem DECLARADOS nos
# metadados, indicam origem sintética assumida (o que pode ser legítimo:
# arte rotulada, publicidade, ilustração). A lista é ilustrativa, não
# exaustiva, e a ausência de nome não prova origem real.
GENERATOR_MARKERS = (
    "stable diffusion",
    "midjourney",
    "dall-e",
    "dall·e",
    "dalle",
    "adobe firefly",
    "firefly",
    "runway",
    "pika labs",
    "sora",
    "imagen",
    "flux.1",
    "comfyui",
    "automatic1111",
    "leonardo.ai",
    "ideogram",
    "kling",
    "luma dream",
    "synthetic media",
    "ai-generated",
    "ai generated",
    "gerado por ia",
    "gerada por ia",
)

# Marcadores textuais associados a credenciais de conteúdo C2PA. A presença
# do marcador NÃO valida a credencial (assinatura, emissor e integridade
# exigem um validador C2PA de verdade); serve apenas como sinal de que há
# proveniência declarada a conferir.
C2PA_MARKERS = (b"c2pa", b"jumb", b"contentcredentials", b"content credentials")

EXTENSION_FORMATS = {
    ".jpg": "jpeg",
    ".jpeg": "jpeg",
    ".png": "png",
    ".webp": "webp",
    ".mp4": "mp4",
    ".m4v": "mp4",
    ".mov": "mp4",
}


@dataclass
class MediaInfo:
    """Fatos extraídos do arquivo, sem juízo de valor."""

    path: str
    size_bytes: int
    format: str = "desconhecido"
    extension: str = ""
    extension_matches: bool | None = None
    width: int | None = None
    height: int | None = None
    has_exif: bool = False
    has_xmp: bool = False
    has_c2pa_marker: bool = False
    metadata_texts: dict[str, str] = field(default_factory=dict)
    software: str | None = None
    camera_make: str | None = None
    camera_model: str | None = None
    capture_datetime: str | None = None  # ISO 8601, quando legível
    creation_datetime: str | None = None  # ISO 8601 (XMP/MP4/PNG tIME)
    generator_markers_found: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    @property
    def has_origin_metadata(self) -> bool:
        """Há algum metadado de origem (EXIF, XMP ou textos embutidos)?"""
        return bool(self.has_exif or self.has_xmp or self.metadata_texts)

    def to_dict(self) -> dict:
        return {
            "path": self.path,
            "size_bytes": self.size_bytes,
            "format": self.format,
            "extension": self.extension,
            "extension_matches": self.extension_matches,
            "width": self.width,
            "height": self.height,
            "has_exif": self.has_exif,
            "has_xmp": self.has_xmp,
            "has_c2pa_marker": self.has_c2pa_marker,
            "metadata_texts": dict(self.metadata_texts),
            "software": self.software,
            "camera_make": self.camera_make,
            "camera_model": self.camera_model,
            "capture_datetime": self.capture_datetime,
            "creation_datetime": self.creation_datetime,
            "generator_markers_found": list(self.generator_markers_found),
            "notes": list(self.notes),
        }


def inspect_bytes(data: bytes, name: str = "arquivo") -> MediaInfo:
    """Inspeciona os bytes de um arquivo de mídia (uso em testes e CLI)."""
    info = MediaInfo(path=name, size_bytes=len(data))
    info.extension = Path(name).suffix.lower()

    if data[:3] == b"\xff\xd8\xff":
        info.format = "jpeg"
        _inspect_jpeg(data, info)
    elif data[:8] == b"\x89PNG\r\n\x1a\n":
        info.format = "png"
        _inspect_png(data, info)
    elif data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        info.format = "webp"
        _inspect_webp(data, info)
    elif len(data) >= 12 and data[4:8] == b"ftyp":
        info.format = "mp4"
        _inspect_mp4(data, info)
    else:
        info.notes.append(
            "Formato não reconhecido pelas assinaturas JPEG/PNG/WebP/MP4; "
            "nenhum metadado foi extraído."
        )

    expected = EXTENSION_FORMATS.get(info.extension)
    if expected is not None and info.format != "desconhecido":
        info.extension_matches = expected == info.format

    lowered = data.lower()
    info.has_c2pa_marker = any(marker in lowered for marker in C2PA_MARKERS)
    if info.has_c2pa_marker:
        info.notes.append(
            "Marcador de proveniência C2PA presente (presença apenas; "
            "assinatura e emissor não foram validados)."
        )

    haystack = " ".join(
        [info.software or "", *info.metadata_texts.values()]
    ).lower()
    info.generator_markers_found = [
        marker for marker in GENERATOR_MARKERS if marker in haystack
    ]
    return info


def inspect_file(path: str | Path) -> MediaInfo:
    p = Path(path)
    return inspect_bytes(p.read_bytes(), name=str(p))


# ---------------------------------------------------------------------------
# JPEG: segmentos APPn (EXIF/XMP), SOF (dimensões) e comentários
# ---------------------------------------------------------------------------

def _inspect_jpeg(data: bytes, info: MediaInfo) -> None:
    pos = 2  # depois do SOI (FF D8)
    while pos + 4 <= len(data):
        if data[pos] != 0xFF:
            break
        marker = data[pos + 1]
        if marker in (0xD9, 0xDA):  # EOI ou início dos dados comprimidos
            break
        length = struct.unpack(">H", data[pos + 2 : pos + 4])[0]
        if length < 2 or pos + 2 + length > len(data):
            info.notes.append("Segmento JPEG truncado; leitura interrompida.")
            break
        segment = data[pos + 4 : pos + 2 + length]
        if marker == 0xE1 and segment[:6] == b"Exif\x00\x00":
            info.has_exif = True
            _parse_exif(segment[6:], info)
        elif marker == 0xE1 and b"xap/1.0" in segment[:40].lower():
            info.has_xmp = True
            _parse_xmp(segment, info)
        elif marker == 0xFE:  # COM
            info.metadata_texts["jpeg_comment"] = _clean_text(segment)
        elif marker in (0xC0, 0xC1, 0xC2) and len(segment) >= 5:
            info.height = struct.unpack(">H", segment[1:3])[0]
            info.width = struct.unpack(">H", segment[3:5])[0]
        pos += 2 + length


# ---------------------------------------------------------------------------
# PNG: IHDR, tEXt/iTXt/zTXt, eXIf, tIME
# ---------------------------------------------------------------------------

def _inspect_png(data: bytes, info: MediaInfo) -> None:
    pos = 8
    while pos + 8 <= len(data):
        length = struct.unpack(">I", data[pos : pos + 4])[0]
        chunk_type = data[pos + 4 : pos + 8]
        chunk = data[pos + 8 : pos + 8 + length]
        if len(chunk) < length:
            info.notes.append("Chunk PNG truncado; leitura interrompida.")
            break
        if chunk_type == b"IHDR" and len(chunk) >= 8:
            info.width, info.height = struct.unpack(">II", chunk[:8])
        elif chunk_type == b"tEXt" and b"\x00" in chunk:
            keyword, _, value = chunk.partition(b"\x00")
            info.metadata_texts[_clean_text(keyword)] = _clean_text(value)
        elif chunk_type == b"iTXt" and b"\x00" in chunk:
            keyword, _, rest = chunk.partition(b"\x00")
            # iTXt: keyword \0 flag método \0 idioma \0 traduzido \0 texto
            parts = rest[2:].split(b"\x00", 2) if len(rest) > 2 else []
            if len(parts) == 3:
                info.metadata_texts[_clean_text(keyword)] = _clean_text(parts[2])
        elif chunk_type == b"eXIf":
            info.has_exif = True
            _parse_exif(chunk, info)
        elif chunk_type == b"tIME" and len(chunk) >= 7:
            year, month, day, hour, minute, second = struct.unpack(
                ">HBBBBB", chunk[:7]
            )
            info.creation_datetime = _iso(year, month, day, hour, minute, second)
        elif chunk_type == b"IEND":
            break
        pos += 12 + length  # tamanho + tipo + dados + CRC

    software = info.metadata_texts.get("Software")
    if software and not info.software:
        info.software = software


# ---------------------------------------------------------------------------
# WebP: chunks RIFF (VP8X dimensões, EXIF, XMP )
# ---------------------------------------------------------------------------

def _inspect_webp(data: bytes, info: MediaInfo) -> None:
    pos = 12
    while pos + 8 <= len(data):
        chunk_type = data[pos : pos + 4]
        length = struct.unpack("<I", data[pos + 4 : pos + 8])[0]
        chunk = data[pos + 8 : pos + 8 + length]
        if chunk_type == b"VP8X" and len(chunk) >= 10:
            info.width = int.from_bytes(chunk[4:7], "little") + 1
            info.height = int.from_bytes(chunk[7:10], "little") + 1
        elif chunk_type == b"EXIF":
            info.has_exif = True
            _parse_exif(chunk, info)
        elif chunk_type == b"XMP ":
            info.has_xmp = True
            _parse_xmp(chunk, info)
        pos += 8 + length + (length % 2)


# ---------------------------------------------------------------------------
# MP4/MOV: caixas de topo e data de criação do mvhd
# ---------------------------------------------------------------------------

_MAC_EPOCH = datetime(1904, 1, 1, tzinfo=timezone.utc)


def _inspect_mp4(data: bytes, info: MediaInfo) -> None:
    pos = 0
    while pos + 8 <= len(data):
        size = struct.unpack(">I", data[pos : pos + 4])[0]
        box_type = data[pos + 4 : pos + 8]
        if size == 1 and pos + 16 <= len(data):  # tamanho estendido de 64 bits
            size = struct.unpack(">Q", data[pos + 8 : pos + 16])[0]
        elif size == 0:
            size = len(data) - pos
        if size < 8 or pos + size > len(data):
            break
        if box_type == b"ftyp":
            info.metadata_texts["ftyp_brand"] = _clean_text(data[pos + 8 : pos + 12])
        elif box_type == b"moov":
            _inspect_moov(data[pos + 8 : pos + size], info)
        pos += size


def _inspect_moov(data: bytes, info: MediaInfo) -> None:
    pos = 0
    while pos + 8 <= len(data):
        size = struct.unpack(">I", data[pos : pos + 4])[0]
        box_type = data[pos + 4 : pos + 8]
        if size < 8 or pos + size > len(data):
            break
        if box_type == b"mvhd" and size >= 20:
            version = data[pos + 8]
            if version == 1 and size >= 28:
                created = struct.unpack(">Q", data[pos + 12 : pos + 20])[0]
            else:
                created = struct.unpack(">I", data[pos + 12 : pos + 16])[0]
            if created:
                moment = _MAC_EPOCH + timedelta(seconds=created)
                info.creation_datetime = moment.isoformat()
        pos += size


# ---------------------------------------------------------------------------
# EXIF (TIFF) mínimo: Software, Make, Model, DateTime, DateTimeOriginal
# ---------------------------------------------------------------------------

_EXIF_TAGS = {0x010F: "make", 0x0110: "model", 0x0131: "software",
              0x0132: "datetime", 0x9003: "datetime_original"}


def _parse_exif(tiff: bytes, info: MediaInfo) -> None:
    try:
        if tiff[:2] == b"II":
            endian = "<"
        elif tiff[:2] == b"MM":
            endian = ">"
        else:
            return
        if struct.unpack(endian + "H", tiff[2:4])[0] != 42:
            return
        ifd0_offset = struct.unpack(endian + "I", tiff[4:8])[0]
        values = _read_ifd(tiff, ifd0_offset, endian)
        exif_offset = values.pop("_exif_ifd_offset", None)
        if exif_offset:
            values.update(_read_ifd(tiff, exif_offset, endian))
    except (struct.error, IndexError):
        info.notes.append("EXIF presente, mas ilegível pela leitura mínima.")
        return

    info.camera_make = values.get("make") or info.camera_make
    info.camera_model = values.get("model") or info.camera_model
    info.software = values.get("software") or info.software
    raw_date = values.get("datetime_original") or values.get("datetime")
    if raw_date:
        info.capture_datetime = _parse_exif_date(raw_date) or info.capture_datetime


def _read_ifd(tiff: bytes, offset: int, endian: str) -> dict:
    values: dict = {}
    if offset + 2 > len(tiff):
        return values
    count = struct.unpack(endian + "H", tiff[offset : offset + 2])[0]
    for i in range(count):
        entry = offset + 2 + i * 12
        if entry + 12 > len(tiff):
            break
        tag, type_, num = struct.unpack(
            endian + "HHI", tiff[entry : entry + 8]
        )
        raw_value = tiff[entry + 8 : entry + 12]
        if tag == 0x8769:  # ponteiro para o sub-IFD EXIF
            values["_exif_ifd_offset"] = struct.unpack(endian + "I", raw_value)[0]
            continue
        name = _EXIF_TAGS.get(tag)
        if name is None or type_ != 2:  # só ASCII interessa aqui
            continue
        if num <= 4:
            raw = raw_value[:num]
        else:
            value_offset = struct.unpack(endian + "I", raw_value)[0]
            raw = tiff[value_offset : value_offset + num]
        values[name] = _clean_text(raw)
    return values


def _parse_exif_date(raw: str) -> str | None:
    # Formato EXIF: "AAAA:MM:DD HH:MM:SS"
    try:
        moment = datetime.strptime(raw.strip(), "%Y:%m:%d %H:%M:%S")
    except ValueError:
        return None
    return moment.isoformat()


# ---------------------------------------------------------------------------
# XMP mínimo: CreatorTool e datas declaradas
# ---------------------------------------------------------------------------

def _parse_xmp(segment: bytes, info: MediaInfo) -> None:
    text = segment.decode("utf-8", errors="ignore")
    tool = re.search(r'CreatorTool="([^"]+)"', text) or re.search(
        r"<xmp:CreatorTool>([^<]+)</xmp:CreatorTool>", text
    )
    if tool and not info.software:
        info.software = tool.group(1).strip()
    created = re.search(r'CreateDate="([^"]+)"', text) or re.search(
        r"<xmp:CreateDate>([^<]+)</xmp:CreateDate>", text
    )
    if created and not info.creation_datetime:
        info.creation_datetime = created.group(1).strip()
    creator = re.search(r"<rdf:li[^>]*>([^<]+)</rdf:li>", text)
    if creator:
        info.metadata_texts.setdefault("xmp_creator", creator.group(1).strip())


def _clean_text(raw: bytes) -> str:
    return raw.decode("utf-8", errors="replace").strip("\x00 \t\r\n")


def _iso(year, month, day, hour, minute, second) -> str | None:
    try:
        return datetime(year, month, day, hour, minute, second).isoformat()
    except ValueError:
        return None
