import os
import json
from datetime import datetime

def criar_confirmacao(arquivo_audio, caminho_nota, status, mensagem=""):
    # nome do arquivo de áudio
    nome_audio = os.path.basename(arquivo_audio)
    # nome da nota (sem extensão)
    nome_nota = os.path.splitext(os.path.basename(caminho_nota))[0]
    # caminho relativo da nota
    caminho_relativo = os.path.relpath(caminho_nota, os.path.dirname(arquivo_audio))
    
    # caminho do arquivo de confirmação
    nome_arquivo = f"{os.path.splitext(os.path.basename(arquivo_audio))[0]}.done.json"
    caminho_confirmacao = os.path.join(os.path.dirname(arquivo_audio), '..', 'confirmacoes', nome_arquivo)
    
    # montar objeto de confirmação
    confirmacao = {
        "audio": nome_audio,
        "status": status,
        "processado_em": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "nota": caminho_relativo,
        "mensagem": mensagem
    }
    
    # escrever no arquivo .done.json
    with open(caminho_confirmacao, 'w', encoding='utf-8') as f:
        json.dump(confirmacao, f, ensure_ascii=False, indent=4)
    
    return caminho_confirmacao