"""Leitura do config.toml do Robin (na raiz do projeto).

Uso:
    import config
    cfg = config.carregar()   # dict com pastas, modelo_whisper, idioma, provedor_llm
    paths = config.PathConfig.get_paths()  # dicionário de pastas
"""
import os

import toml

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
CAMINHO_PADRAO = os.path.join(RAIZ, "config.toml")

# Valores padrão para chaves ausentes no config.toml.
_PADROES = {
    "pasta_audios": os.path.join(RAIZ, "Robin", "audios"),
    "pasta_confirmacoes": os.path.join(RAIZ, "Robin", "confirmacoes"),
    "pasta_notas": os.path.join(RAIZ, "Robin", "notas"),
    "pasta_dados": os.path.join(RAIZ, "Robin", "dados"),
    "modelo_whisper": "large-v3",
    "idioma": "pt",
    "provedor_llm": "ollama",
}


class Config:
    @staticmethod
    def load(caminho=None):
        """Lê o config.toml e devolve um dict; chaves ausentes recebem o padrão."""
        if caminho is None:
            caminho = os.environ.get("ROBIN_CONFIG") or CAMINHO_PADRAO
        with open(caminho, "r", encoding="utf-8") as arquivo:
            dados = toml.load(arquivo)
        cfg = dict(_PADROES)
        cfg.update(dados)
        return cfg


class PathConfig:
    @staticmethod
    def get_paths():
        config = Config.load()
        return {
            'pasta_audios': config['pasta_audios'],
            'pasta_confirmacoes': config['pasta_confirmacoes'],
            'pasta_notas': config['pasta_notas'],
            'pasta_dados': config['pasta_dados'],
            'modelo_whisper': config['modelo_whisper'],
            'idioma': config['idioma'],
            'provedor_llm': config['provedor_llm']
        }


def carregar(caminho=None):
    """Lê o config.toml e devolve um dict; chaves ausentes recebem o padrão."""
    return Config.load(caminho)


def pasta_do_projeto():
    """Pasta raiz do projeto (pai de pc/, docs/ e Robin/)."""
    return RAIZ
