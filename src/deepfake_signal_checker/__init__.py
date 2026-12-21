"""deepfake-signal-checker — triagem de sinais de mídia sintética.

Defensivo e educacional: lê metadados e proveniência, junta o contexto
declarado por quem recebeu a mídia e pontua um checklist explicável.
Sinal não é prova; nenhum modelo de IA, nenhuma promessa de detecção.
"""

from .engine import Assessment, Finding, assess
from .inspect_media import MediaInfo, inspect_bytes, inspect_file
from .rules import RULES, RULES_BY_ID

__version__ = "0.1.0"

__all__ = [
    "Assessment",
    "Finding",
    "MediaInfo",
    "RULES",
    "RULES_BY_ID",
    "assess",
    "inspect_bytes",
    "inspect_file",
    "__version__",
]
