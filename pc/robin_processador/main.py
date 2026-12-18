import os
import time
import json
import hashlib
import sqlite3
import queue
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

from transcricao import transcrever_audio
from organizacao import organizar_nota
from confirmacao import criar_confirmacao
from banco import init_db, calcular_hash, registrar_audio, obter_status, atualizar_status
from vigia import Vigia
from config import PathConfig, Config
from notas import Nota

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
        # Sucesso: criar confirmação com status "ok"
        try:
            criar_confirmacao(arquivo_path, nota_path, 'ok')
        except Exception as e:
            # Falha ao criar .done.json: registra erro, não marcar "ok"
            atualizar_status(arquivo_path, 'erro', str(e))
            return 'erro'
        # Atualizar status para ok (apenas depois que confirmação foi criada)
        atualizar_status(arquivo_path, 'ok')
        return 'ok'
    except Exception as e:
        # LLM falhou: salvar nota só com a transcrição + aviso
        base_name = os.path.splitext(os.path.basename(arquivo_path))[0]
        try:
            nota_path = Nota.salvar_com_transcricao(texto, base_name)
            # Criar confirmação com status "erro" e mensagem clara
            criar_confirmacao(arquivo_path, nota_path, 'erro', mensagem="Falha ao organizar transcrição com LLM; nota salva apenas com transcrição.")
            # Atualizar status no BD para 'erro' (regra: ok só se nota salva)
            atualizar_status(arquivo_path, 'erro')
        except Exception as inner:
            # Ainda assim, registrar no banco para não perder o áudio
            atualizar_status(arquivo_path, 'erro', str(inner))
        # Não atualizar para "ok" — a regra de ouro: ok só se nota salva
        return 'erro'

def main():
    init_db()
    # Iniciar vigia com fila para consumidores
    pasta_audios = PathConfig.get_paths()['pasta_audios']
    fila = queue.Queue()
    vigia = Vigia(pasta_audios, fila)
    vigia.iniciar()
    print(f"Iniciando monitoramento de {pasta_audios}")
    try:
        while True:
            try:
                arquivo = fila.get(timeout=1)
                processar_audio(arquivo)
            except queue.Empty:
                continue
    except KeyboardInterrupt:
        pass
    vigia.parar()

if __name__ == '__main__':
    main()