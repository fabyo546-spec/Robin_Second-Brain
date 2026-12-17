import os
import time
import json
import hashlib
import sqlite3
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

from transcricao import transcrever_audio
from organizacao import organizar_nota
from confirmacao import criar_confirmacao
from banco import init_db, calcular_hash, registrar_audio, obter_status, atualizar_status
from vigia import iniciar_vigia
from config import PathConfig, Config

# Configurações
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
CONFIG_PATH = os.path.join(os.path.dirname(__file__), '..', '..', 'config.toml')
CONFIG = Config.load()
PATHS = PathConfig.get_paths()

AUDIOS_DIR = os.path.join(BASE_DIR, 'Robin', 'audios')
CONFIRMACOES_DIR = os.path.join(BASE_DIR, 'Robin', 'confirmacoes')
NOTAS_DIR = os.path.join(BASE_DIR, 'Robin', 'notas')
DADOS_DIR = os.path.join(BASE_DIR, 'Robin', 'dados')

DB_PATH = os.path.join(DADOS_DIR, 'audios.db')
config = None

def load_config():
    global config
    config = Config.load()

def init_db():
    from banco import init_db as _init_db
    _init_db()

def processar_audio(arquivo_path):
    status = registrar_audio(arquivo_path)
    
    # Verifica se já foi processado com sucesso
    status_atual = obter_status(arquivo_path)
    if status_atual == 'ok':
        return 'já_processado'
    
    # Transcrever
    try:
        texto = transcrever_audio(arquivo_path)
    except Exception as e:
        atualizar_status(arquivo_path, 'erro', str(e))
        return 'erro'
    
    # Organizar nota
    try:
        nota_path = organizar_nota(texto, os.path.splitext(os.path.basename(arquivo_path))[0])
    except Exception as e:
        atualizar_status(arquivo_path, 'erro', str(e))
        return 'erro'
    
    # Criar confirmação
    try:
        criar_confirmacao(arquivo_path, nota_path, 'ok')
    except Exception as e:
        atualizar_status(arquivo_path, 'erro', str(e))
        return 'erro'
    
    # Atualizar status para ok
    atualizar_status(arquivo_path, 'ok')
    return 'ok'

def main():
    init_db()
    iniciar_vigia(PathConfig.get_paths()['pasta_audios'])
    print(f"Iniciando monitoramento de {PathConfig.get_paths()['pasta_audios']}")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        pass

if __name__ == '__main__':
    main()