"""Testes do deepfake-signal-checker — tudo sintético, sem mídia real."""

import json
import struct
import sys
import unittest
import zlib
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from deepfake_signal_checker import assess, inspect_bytes  # noqa: E402
from deepfake_signal_checker.cli import main  # noqa: E402
from deepfake_signal_checker.report import render_markdown  # noqa: E402
from deepfake_signal_checker.rules import RULES, RULES_BY_ID  # noqa: E402


# ---------------------------------------------------------------------------
# Construtores de arquivos sintéticos mínimos
# ---------------------------------------------------------------------------

def make_png(width=8, height=6, texts=None):
    def chunk(kind, data):
        return (
            struct.pack(">I", len(data))
            + kind
            + data
            + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
        )

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    raw = b"".join(b"\x00" + b"\x80\x80\x80" * width for _ in range(height))
    parts = [b"\x89PNG\r\n\x1a\n", chunk(b"IHDR", ihdr)]
    for key, value in (texts or {}).items():
        parts.append(chunk(b"tEXt", key.encode() + b"\x00" + value.encode()))
    parts += [chunk(b"IDAT", zlib.compress(raw)), chunk(b"IEND", b"")]
    return b"".join(parts)


def make_tiff():
    """TIFF little-endian com Make, Software, DateTime e DateTimeOriginal."""
    strings = {
        "make": b"MarcaSintetica\x00",
        "software": b"Editor Comum 1.0\x00",
        "datetime": b"2026:12:01 10:00:00\x00",
        "original": b"2026:12:01 09:59:00\x00",
    }
    # Layout: header(8) + IFD0(2+4*12+4) + subIFD(2+1*12+4) + strings
    ifd0_offset = 8
    subifd_offset = ifd0_offset + 2 + 4 * 12 + 4
    data_offset = subifd_offset + 2 + 12 + 4
    offsets = {}
    cursor = data_offset
    for name, raw in strings.items():
        offsets[name] = cursor
        cursor += len(raw)

    def entry(tag, type_, count, value):
        return struct.pack("<HHI", tag, type_, count) + value

    def ascii_entry(tag, name):
        raw = strings[name]
        return entry(tag, 2, len(raw), struct.pack("<I", offsets[name]))

    ifd0 = struct.pack("<H", 4)
    ifd0 += ascii_entry(0x010F, "make")
    ifd0 += ascii_entry(0x0131, "software")
    ifd0 += ascii_entry(0x0132, "datetime")
    ifd0 += entry(0x8769, 4, 1, struct.pack("<I", subifd_offset))
    ifd0 += struct.pack("<I", 0)

    subifd = struct.pack("<H", 1)
    subifd += ascii_entry(0x9003, "original")
    subifd += struct.pack("<I", 0)

    header = b"II" + struct.pack("<H", 42) + struct.pack("<I", ifd0_offset)
    blob = header + ifd0 + subifd
    for name in ("make", "software", "datetime", "original"):
        blob += strings[name]
    return blob


def make_jpeg(width=640, height=480, with_exif=True):
    parts = [b"\xff\xd8"]
    if with_exif:
        payload = b"Exif\x00\x00" + make_tiff()
        parts.append(b"\xff\xe1" + struct.pack(">H", len(payload) + 2) + payload)
    sof = struct.pack(">BHHB", 8, height, width, 3) + b"\x01\x22\x00\x02\x11\x01\x03\x11\x01"
    parts.append(b"\xff\xc0" + struct.pack(">H", len(sof) + 2) + sof)
    parts.append(b"\xff\xd9")
    return b"".join(parts)


def make_mp4(created=datetime(2026, 12, 1, 12, 0, tzinfo=timezone.utc)):
    mac_epoch = datetime(1904, 1, 1, tzinfo=timezone.utc)
    seconds = int((created - mac_epoch).total_seconds())
    mvhd_body = b"\x00\x00\x00\x00" + struct.pack(">II", seconds, seconds)
    mvhd = struct.pack(">I", 8 + len(mvhd_body)) + b"mvhd" + mvhd_body
    moov = struct.pack(">I", 8 + len(mvhd)) + b"moov" + mvhd
    ftyp_body = b"isom" + struct.pack(">I", 512) + b"isomiso2"
    ftyp = struct.pack(">I", 8 + len(ftyp_body)) + b"ftyp" + ftyp_body
    return ftyp + moov


def make_webp(width=320, height=240):
    vp8x = b"\x00\x00\x00\x00" + (width - 1).to_bytes(3, "little") + (height - 1).to_bytes(3, "little")
    chunk = b"VP8X" + struct.pack("<I", len(vp8x)) + vp8x
    riff_size = 4 + len(chunk)
    return b"RIFF" + struct.pack("<I", riff_size) + b"WEBP" + chunk


# ---------------------------------------------------------------------------
# Inspeção de metadados
# ---------------------------------------------------------------------------

class TestInspect(unittest.TestCase):
    def test_png_sem_metadados(self):
        info = inspect_bytes(make_png(), "foto.png")
        self.assertEqual(info.format, "png")
        self.assertEqual((info.width, info.height), (8, 6))
        self.assertFalse(info.has_origin_metadata)
        self.assertFalse(info.has_c2pa_marker)
        self.assertTrue(info.extension_matches)

    def test_png_software_gerador_declarado(self):
        info = inspect_bytes(
            make_png(texts={"Software": "Stable Diffusion (teste)"}), "arte.png"
        )
        self.assertIn("stable diffusion", info.generator_markers_found)
        self.assertTrue(info.has_origin_metadata)

    def test_png_marcador_c2pa(self):
        info = inspect_bytes(
            make_png(texts={"Description": "c2pa test fixture"}), "foto.png"
        )
        self.assertTrue(info.has_c2pa_marker)

    def test_jpeg_exif(self):
        info = inspect_bytes(make_jpeg(), "foto.jpg")
        self.assertEqual(info.format, "jpeg")
        self.assertEqual((info.width, info.height), (640, 480))
        self.assertTrue(info.has_exif)
        self.assertEqual(info.camera_make, "MarcaSintetica")
        self.assertEqual(info.software, "Editor Comum 1.0")
        self.assertEqual(info.capture_datetime, "2026-12-01T09:59:00")

    def test_jpeg_sem_exif(self):
        info = inspect_bytes(make_jpeg(with_exif=False), "foto.jpg")
        self.assertFalse(info.has_exif)
        self.assertFalse(info.has_origin_metadata)

    def test_extensao_incompativel(self):
        info = inspect_bytes(make_png(), "foto.jpg")
        self.assertFalse(info.extension_matches)

    def test_mp4_data_criacao(self):
        info = inspect_bytes(make_mp4(), "video.mp4")
        self.assertEqual(info.format, "mp4")
        self.assertTrue(info.creation_datetime.startswith("2026-12-01T12:00:00"))

    def test_webp_dimensoes(self):
        info = inspect_bytes(make_webp(), "foto.webp")
        self.assertEqual(info.format, "webp")
        self.assertEqual((info.width, info.height), (320, 240))

    def test_formato_desconhecido_nao_quebra(self):
        info = inspect_bytes(b"isto nao e midia", "arquivo.bin")
        self.assertEqual(info.format, "desconhecido")
        self.assertIsNone(info.extension_matches)

    def test_arquivo_vazio_nao_quebra(self):
        info = inspect_bytes(b"", "vazio.jpg")
        self.assertEqual(info.size_bytes, 0)


# ---------------------------------------------------------------------------
# Motor do checklist
# ---------------------------------------------------------------------------

def rule_ids(assessment):
    return [f.rule.id for f in assessment.findings]


class TestAssess(unittest.TestCase):
    def test_sem_c2pa_e_sem_metadados_valem_pouco(self):
        # Sinais fracos e comuns em mídia real não podem gerar alarme.
        result = assess(media=inspect_bytes(make_png(), "foto.png"))
        self.assertEqual(result.score, 5 + 8)
        self.assertEqual(result.band, "poucos sinais")

    def test_gerador_declarado_pontua_alto_mas_com_explicacao_legitima(self):
        media = inspect_bytes(
            make_png(texts={"Software": "Midjourney (rotulado)"}), "arte.png"
        )
        result = assess(media=media)
        self.assertIn("software_gerador_declarado", rule_ids(result))
        finding = next(
            f for f in result.findings if f.rule.id == "software_gerador_declarado"
        )
        self.assertIn("rotulado", finding.rule.legitimate_explanations)

    def test_c2pa_presente_e_atenuante(self):
        media = inspect_bytes(
            make_png(texts={"Description": "c2pa fixture"}), "foto.png"
        )
        result = assess(media=media)
        self.assertIn("c2pa_presente", rule_ids(result))
        self.assertNotIn("sem_credencial_c2pa", rule_ids(result))

    def test_metadados_coerentes_atenuam(self):
        result = assess(media=inspect_bytes(make_jpeg(), "foto.jpg"))
        self.assertIn("metadados_coerentes", rule_ids(result))
        self.assertEqual(result.score, 0)  # +5 (sem C2PA) -10, piso em 0

    def test_data_inconsistente_com_declarada(self):
        media = inspect_bytes(make_jpeg(), "foto.jpg")  # captura 2026-12-01
        result = assess(media=media, context={"data_declarada": "2026-12-20"})
        self.assertIn("datas_inconsistentes", rule_ids(result))
        self.assertNotIn("metadados_coerentes", rule_ids(result))

    def test_data_dentro_da_tolerancia(self):
        media = inspect_bytes(make_jpeg(), "foto.jpg")
        result = assess(media=media, context={"data_declarada": "2026-12-02"})
        self.assertNotIn("datas_inconsistentes", rule_ids(result))

    def test_dimensoes_incompativeis(self):
        media = inspect_bytes(make_jpeg(), "foto.jpg")
        result = assess(
            media=media,
            context={"largura_declarada": 4000, "altura_declarada": 3000},
        )
        self.assertIn("dimensoes_incompativeis", rule_ids(result))

    def test_contexto_falso_familiar(self):
        result = assess(
            context={
                "canal_nao_verificado": True,
                "pressao_urgencia_sigilo": True,
                "recusa_interacao_ao_vivo": True,
                "sem_arquivo_original": True,
            }
        )
        self.assertEqual(result.score, 15 + 20 + 15 + 8)
        self.assertIn("verificar", result.band)

    def test_confirmacao_fora_do_canal_reduz(self):
        result = assess(
            context={
                "sem_arquivo_original": True,
                "confirmado_fora_do_canal": True,
                "interacao_ao_vivo_ok": True,
            }
        )
        self.assertEqual(result.score, 0)

    def test_score_tem_teto_100(self):
        context = {
            rule.id: True
            for rule in RULES
            if rule.category == "contexto"
        }
        result = assess(context=context)
        self.assertLessEqual(result.score, 100)

    def test_chave_desconhecida_vira_aviso(self):
        result = assess(context={"sinal_inventado": True})
        self.assertTrue(any("desconhecida" in w for w in result.warnings))

    def test_valor_nao_booleano_vira_aviso(self):
        result = assess(context={"canal_nao_verificado": "sim"})
        self.assertTrue(any("canal_nao_verificado" in w for w in result.warnings))
        self.assertEqual(result.score, 0)

    def test_sem_arquivo_avisa(self):
        result = assess(context={"pressao_urgencia_sigilo": True})
        self.assertTrue(any("Nenhum arquivo" in w for w in result.warnings))

    def test_toda_regra_tem_explicacao_legitima_e_fonte(self):
        for rule in RULES:
            self.assertTrue(rule.explanation, rule.id)
            self.assertTrue(rule.legitimate_explanations, rule.id)
            self.assertTrue(rule.source, rule.id)

    def test_ids_unicos(self):
        self.assertEqual(len(RULES), len(RULES_BY_ID))


# ---------------------------------------------------------------------------
# Relatório e CLI
# ---------------------------------------------------------------------------

class TestReportAndCli(unittest.TestCase):
    def test_relatorio_contem_limites(self):
        media = inspect_bytes(make_png(), "foto.png")
        text = render_markdown(assess(media=media), media=media)
        self.assertIn("Sinal não é prova", text)
        self.assertIn("fora do canal", text)
        self.assertIn("Explicações legítimas possíveis", text)

    def test_to_dict_serializavel(self):
        result = assess(context={"pressao_urgencia_sigilo": True})
        payload = json.loads(json.dumps(result.to_dict(), ensure_ascii=False))
        self.assertEqual(payload["score"], 20)
        self.assertIn("disclaimer", payload)

    def test_cli_rules(self):
        self.assertEqual(main(["rules"]), 0)

    def test_cli_check_contexto_exemplo(self):
        example = (
            Path(__file__).resolve().parents[1]
            / "examples"
            / "caso-falso-familiar.json"
        )
        self.assertEqual(
            main(["check", "--contexto", str(example), "--format", "json"]), 0
        )

    def test_cli_arquivo_inexistente(self):
        self.assertEqual(main(["check", "/nao/existe/foto.jpg"]), 2)

    def test_exemplos_json_validos(self):
        examples_dir = Path(__file__).resolve().parents[1] / "examples"
        for path in examples_dir.glob("caso-*.json"):
            data = json.loads(path.read_text(encoding="utf-8"))
            result = assess(context=data)
            self.assertGreaterEqual(result.score, 0, path.name)


if __name__ == "__main__":
    unittest.main()
