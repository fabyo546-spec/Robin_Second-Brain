# Robin — Instruções do Projeto

## Princípios (Seção 1)
- Simples antes de esperto
- Nunca perder uma gravação
- Nunca apagar nada sem confirmação
- Assertividade vale mais que velocidade

## Estrutura de Pastas (Seção 4)

### Celular (Robin)
- `Robin/audios/` — gravações (sincroniza celular → PC)
- `Robin/confirmacoes/` — confirmações vindas do PC (sincroniza PC → celular)
- `Robin/backup/` — áudios já transcritos (fica só no celular, não sincroniza)

### PC (Robin Processador)
- `Robin/audios/` — recebe os áudios
- `Robin/confirmacoes/` — onde o Processador escreve as confirmações
- `Robin/notas/` — notas finais em Markdown (compatível com Obsidian)
- `Robin/dados/` — banco SQLite, logs e configuração

## Contrato entre Apps (Seção 5)

**Nome dos áudios:** `AAAA-MM-DD_HH-MM-SS.m4a` (ex.: `2026-12-14_15-32-08.m4a`)

**Arquivo parcial:** `.part` enquanto grava; renomeado para `.m4a` ao terminar. O Syncthing ignora `*.part` (via `.stignore`).

**Confirmação:** para cada áudio processado, o PC cria `AAAA-MM-DD_HH-MM-SS.done.json` em `confirmacoes/`:
- `audio`: nome do arquivo de áudio
- `status`: `ok` ou `erro`
- `processado_em`: data e hora
- `nota`: caminho relativo da nota gerada
- `mensagem`: texto curto em caso de erro

**Regra de ouro:** o celular só oferece mover para o backup áudios cuja confirmação tenha `status: ok`.

## Módulos do PC — Robin Processador (Seção 7)

- `config.py` — leitura do `config.toml`
- `banco.py` — SQLite para hash, status, datas, erros
- `transcricao.py` — faster-whisper com vad_filter
- `organizacao.py` — LLM para organizar texto (interface única para provedores)
- `notas.py` — salvar nota em Markdown com o formato definido
- `confirmacao.py` — criar `.done.json` em `confirmacoes/`
- `vigia.py` — watchdog para monitorar pasta `audios`
- `main.py` — ponto de entrada

## Sincronização (Seção 9)

- Syncthing nos dois lados
- Pasta `audios`: celular envia, PC recebe, com **Ignore Delete** no PC
- Pasta `confirmacoes`: PC envia, celular recebe
- `backup` fica fora da sincronização
- `.stignore` com `*.part`

## Marcos e Critérios de Aceite (Seção 10)

1. Processador: áudio em `audios/` → gera nota e `.done.json`; reprocessar não duplica; áudio corrompido → `erro` sem derrubar app
2. Gravador: 30 min com tela bloqueada sem perder nada; nome correto
3. Sincronização ponta a ponta: gravar no celular → nota pronta no PC sem tocar em nada além do botão
4. Limpeza com backup: cartão só para áudios `ok`; mover/restaurar/limpar funcionam
5. Acabamento cozy: tema claro/escuro, animação, textos, ícone