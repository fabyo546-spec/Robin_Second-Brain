import os
import hashlib
import sqlite3
import time

DB_PATH = os.path.join(os.path.dirname(__file__), '..', '..', 'Robin', 'dados', 'audios.db')

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS audios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            filename TEXT,
            hash TEXT UNIQUE,
            status TEXT,
            processado_em TEXT,
            nota_path TEXT,
            erro_mensagem TEXT
        )
    ''')
    conn.commit()
    conn.close()

def calcular_hash(arquivo_path):
    h = hashlib.sha256()
    with open(arquivo_path, 'rb') as f:
        for chunk in iter(lambda: f.read(4096), b''):
            h.update(chunk)
    return h.hexdigest()

def registrar_audio(arquivo_path):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    hash_val = calcular_hash(arquivo_path)
    cursor.execute('SELECT status FROM audios WHERE hash = ?', (hash_val,))
    registro = cursor.fetchone()
    if registro:
        status = registro[0]
        conn.close()
        return status
    # novo arquivo
    status = 'pendente'
    data_atual = time.strftime('%Y-%m-%d %H:%M:%S')
    cursor.execute('''
        INSERT INTO audios (filename, hash, status, processado_em)
        VALUES (?, ?, ?, ?)
    ''', (os.path.basename(arquivo_path), hash_val, status, data_atual))
    conn.commit()
    conn.close()
    return status

def obter_status(arquivo_path):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    try:
        hash_val = calcular_hash(arquivo_path)
    except FileNotFoundError:
        conn.close()
        return 'não_encontrado'
    cursor.execute('SELECT status FROM audios WHERE hash = ?', (hash_val,))
    registro = cursor.fetchone()
    conn.close()
    return registro[0] if registro else 'não_encontrado'

def atualizar_status(arquivo_path, novo_status, erro_mensagem=None):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    hash_val = calcular_hash(arquivo_path)
    if novo_status == 'ok':
        data_atual = time.strftime('%Y-%m-%d %H:%M:%S')
        cursor.execute('''
            UPDATE audios 
            SET status = ?, processado_em = ?, nota_path = ?
            WHERE hash = ?
        ''', (novo_status, data_atual, None, hash_val))
    else:
        data_atual = time.strftime('%Y-%m-%d %H:%M:%S')
        cursor.execute('''
            UPDATE audios 
            SET status = ?, erro_mensagem = ?, processado_em = ?
            WHERE hash = ?
        ''', (novo_status, str(erro_mensagem), data_atual, hash_val))
    conn.commit()
    conn.close()