"""Organização da transcrição por LLM.

Expor uma única função `organizar_nota(texto_transcricao, nome_arquivo)` que,
conforme o valor de `provedor_llm` no `config.toml`, usa:

- "ollama" : roda o modelo local via `ollama run <model> <prompt>`.
- "openai_compatible" : chama uma API compatível com OpenAI (ex.: OpenFreellmapi),
  usando a URL base e a chave das variáveis de ambiente definidas no
  `config.toml` (seções `llm_openai_compatible.base_url_env` e
  `llm_openai_compatible.api_key_env`).

O prompt em português é fixo; o LLM deve separar o dito do que é suposição e
omitir seções vazias. Se o LLM falhar, a nota é salva apenas com a transcrição
e o erro é registado.

Regra de ouro: status "ok" SOMENTE se a nota foi salva com sucesso.
"""
import json
import os
import subprocess
import urllib.request
import urllib.error

from config import carregar

cfg = carregar()
PROVEDOR = cfg.get("provedor_llm", "ollama")

# --- Dados do provedor Ollama (se configurado) ---
# O modelo a ser usado com Ollama pode vir de cfg["llm_ollama"]["modelo"],
# mas o código usa "large-v3" por padrão (compatível com o Whisper).

# --- Dados do provedor OpenAI-compatível ---
# Os nomes das variáveis de ambiente vêm do config.toml, seção llm_openai_compatible.
OOPENAI_BASE_ENV = cfg.get("llm_openai_compatible", {}).get(
    "base_url_env", "OPENAI_COMPATIBLE_BASE_URL"
)
OOPENAI_KEY_ENV = cfg.get("llm_openai_compatible", {}).get(
    "api_key_env", "OPENAI_COMPATIBLE_API_KEY"
)

BASE_URL = os.environ.get(OOPENAI_BASE_ENV, "").rstrip("/")
API_KEY = os.environ.get(OOPENAI_KEY_ENV, "")

# --- prompt fixo em Português ---
_PROMPT_ORGANIZAR = """Você vai organizar a seguinte transcrição de áudio em um formato Markdown estruturado.

Transcrição:
{texto}

Formato esperado:
- Cabeçalho com data, hora, duração e nome do arquivo original.
- Resumo em poucas linhas.
- Decisões, Pendências, Sugestões e Hipóteses (separar o que foi dito do que é suposição).
- Transcrição completa ao final, sem cortes.
- Se uma seção não tiver conteúdo, ela é omitida. Não inventar conteúdo.
"""


def _organizar_com_ollama(prompt: str) -> str:
    cmd = ["ollama", "run", "large-v3", prompt]
    resultado = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    if resultado.returncode != 0:
        raise Exception(f"Erro ao organizar nota com Ollama: {resultado.stderr}")
    return resultado.stdout.strip()


def _organizar_com_api(prompt: str) -> str:
    """Chama API OpenAI-compatível usando urllib (stdlib, sem novas dependências)."""
    if not BASE_URL or not API_KEY:
        raise Exception(
            f"Variáveis de ambiente {OOPENAI_BASE_ENV} e {OOPENAI_KEY_ENV} "
            "devem estar definidas para o provedor openai_compatible."
        )
    url = f"{BASE_URL}/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": "large-v3",
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.3,
    }
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=300) as resposta:
        corpo = resposta.read().decode("utf-8")
    resultado = json.loads(corpo)
    if "choices" not in resultado or not resultado["choices"]:
        raise Exception(f"Resposta inesperada da API: {corpo}")
    return resultado["choices"][0]["message"]["content"].strip()


def organizar_nota(texto_transcricao, nome_arquivo):
    """Organiza a transcrição usando o provedor configurado e salva a nota em Markdown.

    Retorna o caminho da nota gerada.
    """
    prompt = _PROMPT_ORGANIZAR.format(texto=texto_transcricao)

    try:
        if PROVEDOR == "ollama":
            texto_organizado = _organizar_com_ollama(prompt)
        elif PROVEDOR == "openai_compatible":
            texto_organizado = _organizar_com_api(prompt)
        else:
            raise Exception(f"Provedor de LLM desconhecido: {PROVEDOR}")
    except Exception as e:
        # LLM falhou: a exception será capturada pelo caller (main.py),
        # que salvará a nota só com a transcrição e status "erro".
        raise Exception(f"Falha ao organizar com o provedor {PROVEDOR}: {e}") from e

    # Caminho da nota
    pasta_notas = os.path.join(os.path.dirname(__file__), "..", "..", "Robin", "notas")
    os.makedirs(pasta_notas, exist_ok=True)
    nome_nota = f"{nome_arquivo}.md"
    caminho_nota = os.path.join(pasta_notas, nome_nota)

    # Escreve a nota (sempre com a transcrição completa ao final)
    with open(caminho_nota, "w", encoding="utf-8") as f:
        f.write(texto_organizado)

    return caminho_nota
