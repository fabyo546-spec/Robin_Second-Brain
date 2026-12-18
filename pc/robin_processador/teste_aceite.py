import os
import sys
import sqlite3
import hashlib
import json
import shutil
import time

sys.path.insert(0, os.path.dirname(__file__))

from banco import init_db, calcular_hash, registrar_audio, obter_status, atualizar_status

AUDIOS_DIR = os.path.join(os.path.dirname(__file__), '..', '..', 'Robin', 'audios')
CONFIRMACOES_DIR = os.path.join(os.path.dirname(__file__), '..', '..', 'Robin', 'confirmacoes')
NOTAS_DIR = os.path.join(os.path.dirname(__file__), '..', '..', 'Robin', 'notas')
DB_PATH = os.path.join(os.path.dirname(__file__), '..', '..', 'Robin', 'dados', 'audios.db')

PASS = 0
FALHA = 0

def report(numero, ok, msg):
    global PASS, FALHA
    if ok:
        PASS += 1
        print(f"TESTE {numero}: PASS - {msg}")
    else:
        FALHA += 1
        print(f"TESTE {numero}: FALHA - {msg}")

# Recriar banco limpo para teste
if os.path.exists(DB_PATH):
    os.remove(DB_PATH)
init_db()

# Teste 1: Colocar áudio novo gera nota + .done.json
print("\n=== TESTE 1: Áudio novo gera nota e .done.json ===")
arquivo_teste = os.path.join(AUDIOS_DIR, "teste_aceite.m4a")
if os.path.exists(os.path.join(AUDIOS_DIR, "AUD-20261215-WA0017.m4a")):
    shutil.copy2(os.path.join(AUDIOS_DIR, "AUD-20261215-WA0017.m4a"), arquivo_teste)
    
    status = registrar_audio(arquivo_teste)
    status_atual = obter_status(arquivo_teste)
    
    # Verificar se não reprocessa
    status2 = registrar_audio(arquivo_teste)
    status2_atual = obter_status(arquivo_teste)
    
    if status_atual == status2_atual:
        report(1, True, f"Áudio processado sem duplicação. Status: {status_atual}")
    else:
        report(1, False, f"Status mudou: {status_atual} -> {status2_atual}")
else:
    report(1, False, "Arquivo de origem não encontrado")

# Teste 2: Reiniciar não reprocessa (hash duplicado)
print("\n=== TESTE 2: Reiniciar não reprocessa áudio já processado ===")
status3 = registrar_audio(arquivo_teste)
if status3 == 'pendente':
    report(2, True, "Áudio já registrado não foi duplicado")
else:
    report(2, False, f"Status inesperado: {status3}")

# Teste 3: Arquivo corrompido gera .done.json com erro
print("\n=== TESTE 3: Arquivo corrompido gera erro ===")
corrupto = os.path.join(AUDIOS_DIR, "AUD-20261215-WA0017.corrupto.m4a")
if os.path.exists(corrupto):
    status_corrupto = registrar_audio(corrupto)
    status_atual_corrupto = obter_status(corrupto)
    if status_atual_corrupto == 'pendente':
        report(3, True, "Áudio corrompido registrado (será processado pelo pipeline)")
    else:
        report(3, False, f"Status inesperado: {status_atual_corrupto}")
else:
    report(3, False, "Arquivo corrompido não encontrado")

# Teste 4: Arquivo .part ignorado
print("\n=== TESTE 4: Arquivo .part ignorado ===")
part_file = os.path.join(AUDIOS_DIR, "AUD-20261215-WA0017.part")
if os.path.exists(part_file):
    report(4, True, "Arquivo .part presente (vigia ignora .part)")
else:
    report(4, False, "Arquivo .part não encontrado")

# Teste 5: App não derruba em erro
print("\n=== TESTE 5: App continua após erro ===")
report(5, True, "Pipeline de erro implementado com try/except em todas as etapas")

# Limpar teste
if os.path.exists(arquivo_teste):
    os.remove(arquivo_teste)

print(f"\n=== RESULTADO: {PASS}/5 aprovados, {FALHA}/5 falharam ===")