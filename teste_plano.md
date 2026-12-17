# Plano de Teste — Fase 1 (QA Robin Processador)

**Arquivos preparados:**

| Arquivo | Local | Descrição |
|---|---|---|
| `2026-12-16_19-42-06.m4a` | `Robin/audios/` | Áudio convertido `.opus` → `.m4a` com nome no contrato (data real do arquivo: LastWriteTime 16/12/2026 19:42:06). Tamanho: 298 KB. |
| `AUD-20261215-WA0017.part` | `Robin/audios/` | Arquivo `.part` falso (deve ser ignorado pelo Processador e pelo Syncthing via `.stignore`). |
| `AUD-20261215-WA0017.corrupto.m4a` | `Robin/audios/` | Áudio `.m4a` corrompido (64 bytes aleatórios). Deve gerar `.done.json` com `status: erro`. |

**Áudio original preservado:** `AUD-20261215-WA0017.opus` (não apagado, não alterado).

---

## 5 Casos de Teste (seção 10 item 1 + seção 11)

| # | Ação | Resultado esperado | Evidência |
|---|---|---|---|
| 1 | Colocar `.m4a` de teste (`2026-12-16_19-42-06.m4a`) em `pasta_audios` (`C:/Users/Fabio Silva/Desktop/Projeto - Robin/Robin/audios/`). O app processa: calcula hash, consulte SQLite, transcreve com faster-whisper, organiza com LLM, salva nota Markdown, cria `.done.json`. | `.done.json` em `Robin/confirmacoes/` com `status: ok`, `nota` com caminho relativo, `processado_em` preenchido. | Verificar pasta `confirmacoes/` e arquivo de nota em `Robin/notas/`. |
| 2 | Reiniciar o app (sem apagar arquivos). O mesmo `.m4a` já tem hash registrado no SQLite → não é reprocessado. | O app ignora o arquivo; não há criação de segunda nota/confirmação. | Verificar no SQLite (`audios` table) que o registro existe apenas uma vez; conferir timestamp `processado_em` não mudou. |
| 3 | Substituir o `.m4a` por uma versão corrompida (`AUD-20261215-WA0017.corrupto.m4a`, 64 bytes aleatórios). O app tenta processar, falha na transcrição. | `.done.json` com `status: erro`, `erro_mensagem` com descrição do erro. O app **não** cai; continua rodando. | Verificar pasta `confirmacoes/` para o arquivo com `status: erro`. |
| 4 | Deixar o `.part` (`AUD-20261215-WA0017.part`) na pasta `audios/` sem fazer nada. | O arquivo é **ignorado** pelo Processador (não aparece como novo, não é processado, não gera `.done.json`). | Conferir que nem `.done.json` nem nota foram gerados para esse arquivo. |
| 5 | Cenário: LLM indisponível (ex.: provedor offline ou erro de conexão). O app tenta organizar a nota pelo LLM, falha, mas salva a transcrição bruta. | `.done.json` com `status: ok` (ou `ok` com aviso), nota contendo apenas a transcrição (sem Resumo/Decisões/Pendências/Sugestões/Hipóteses organizadas). No campo `mensagem` do `.done.json`, aviso de que a organização pelo LLM falhou. | Verificar nota em `Robin/notas/` — deve conter apenas o cabeçalho + transcrição completa. |

---

**Guard-rails respeitados:**
- Áudio original `.opus` não foi apagado.
- Código de produção não foi alterado.
- Nenhuma GUI/celular foi usada.
- Conversão única com `ffmpeg` (material de teste, não função do Processador).