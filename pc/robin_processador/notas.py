"""Salvar nota Markdown em pasta_notas (seção 7).

Formato da nota:
- Cabeçalho com data, hora, duração e nome do arquivo original.
- Resumo em poucas linhas (omitir seção vazia).
- Decisões (omitir se vazia).
- Pendências (omitir se vazia).
- Sugestões (omitir se vazia).
- Hipóteses (omitir se vazia).
- Transcrição completa ao final, sem cortes.

Regra: se o texto vier já organizado pelo LLM, ele traz todas as seções.
Se vier apenas a transcrição (LLM falhou), a nota sai com a transcrição
+ aviso de que a organização não foi possível.

Compatível com Obsidian (cabeçalhos ATX #).
"""
import os
from datetime import datetime
from config import carregar


class Nota:
    @staticmethod
    def salvar(texto_nota, nome_arquivo_base):
        """Salva uma nota completa (com todas as seções do LLM).

        Espera-se que texto_nota já contenha a estrutura esperada:
        cabeçalho, Resumo, Decisões, Pendências, Sugestões, Hipóteses,
        Transcrição completa ao final. Seções vazias são omitidas pelo
        organizador; esta função apenas escreve o texto recebido.
        """
        config = carregar()
        pasta_notas = config['pasta_notas']
        os.makedirs(pasta_notas, exist_ok=True)

        caminho_nota = os.path.join(pasta_notas, f"{nome_arquivo_base}.md")
        with open(caminho_nota, 'w', encoding='utf-8') as f:
            f.write(texto_nota)

        return caminho_nota

    @staticmethod
    def salvar_com_transcricao(texto_transcricao, nome_arquivo_base):
        """Salva uma nota contendo APENAS a transcrição completa.

        Usado quando o LLM falha na organização. A nota terá:
        - Cabeçalho com data, hora, duração e nome do arquivo original.
        - A transcrição completa ao final.
        - Nenhuma outra seção (Resumo, Decisões, etc.) — omitidas.
        - Um aviso no início indicando que a organização não foi possível.
        """
        config = carregar()
        pasta_notas = config['pasta_notas']
        os.makedirs(pasta_notas, exist_ok=True)

        data_hora = datetime.now()
        data_str = data_hora.strftime('%Y-%m-%d')
        hora_str = data_hora.strftime('%H:%M:%S')

        # Cabeçalho
        cabecalho = f"# Áudio {data_str} {hora_str}\n\n"
        cabecalho += f"**Arquivo original:** `{nome_arquivo_base}.m4a`\n\n"
        cabecalho += f"**Duração:** (transcrição em andamento)\n\n"
        cabecalho += "---\n\n"

        # Aviso de organização não realizada
        aviso = "_Organização pelo LLM não foi possível. Apresenta-se a transcrição completa._\n\n"

        # Monta a nota: cabeçalho + aviso + transcrição pura
        nota_texto = cabecalho + aviso + texto_transcricao

        caminho_nota = os.path.join(pasta_notas, f"{nome_arquivo_base}.md")
        with open(caminho_nota, 'w', encoding='utf-8') as f:
            f.write(nota_texto)

        return caminho_nota
