"""Transcrição de áudio em português usando faster-whisper.

Usa a API Python em vez do subprocesso CLI para maior robustez.
Configurações vindo do config.toml (modelo_whisper, idioma).
"""
import logging
import os

from config import carregar

cfg = carregar()
MODELO_NOME = cfg["modelo_whisper"]
IDIOMA = cfg["idioma"]

log = logging.getLogger("robin.transcricao")


def transcrever_audio(arquivo_path):
    """Transcreve um ficheiro .m4a em português com faster-whisper.

    Retorna o texto completo (sem cortes), já com VAD filtrando silêncio.
    Lança Exception se a transcrição falhar (áudio corrompido, modelo etc).
    """
    from faster_whisper import WhisperModel

    # Garante pasta de dados/cache do modelo
    os.makedirs(os.path.dirname(os.path.abspath(arquivo_path)), exist_ok=True)

    model = MODELO_NOME  # large-v3
    # compute_type 'int8' para GPU com menos memória (GTX 1050). Use 'float32' se tiver GPU maior.
    compute_type = "int8"

    log.info("Carregando modelo Whisper %s (compute_type=%s)", model, compute_type)
    whisper_model = WhisperModel(model, device="cpu", compute_type=compute_type)

    log.info("Transcrevendo %s", os.path.basename(arquivo_path))
    segments, info = whisper_model.transcribe(
        arquivo_path,
        language=IDIOMA,
        vad_filter=True,  # filtra silêncio detectado pelo VAD
    )

    # Concatenar todo o texto dos segments em uma única string
    textos = [seg.text for seg in segments]
    texto_completo = " ".join(textos)

    # Normalizar espaços em excesso
    import re
    texto_completo = re.sub(r"\s+", " ", texto_completo).strip()

    log.info(
        "Transcrição completa: %s (%d segment(s))",
        texto_completo[:80],
        len(textos),
    )
    return texto_completo
