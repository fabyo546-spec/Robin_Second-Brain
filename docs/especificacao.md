# Robin — Especificação do MVP (Gravador + Processador)

Documento-base para desenvolvimento por vibe-coding no OpenBot. Descreve os dois apps do MVP, a stack, o estilo visual e o contrato entre eles.

## 1. Visão geral

O Robin é uma memória externa por voz. Nesta primeira versão ele é dividido em dois apps pequenos e independentes:

- **Robin Gravador (celular, POCO C75):** abre, aperta um botão, grava. Guarda os áudios numa pasta. Nada de transcrição, LLM ou internet no celular.
- **Robin Processador (PC, Windows):** quando os áudios chegam por sincronização, transcreve, organiza em notas e avisa o celular que terminou.

O celular só grava e guarda. O PC faz todo o trabalho pesado. Os dois conversam apenas por arquivos em pastas sincronizadas.

**Princípios:** simples antes de esperto; nunca perder uma gravação; nunca apagar nada sem confirmação; assertividade vale mais que velocidade.

## 2. Fora do escopo do MVP

Para não travar o projeto, ficam para depois: gravação contínua, palavra-chave "Jarvis", voz do Robin (TTS), personalidade conversacional, busca semântica/RAG, perguntas sobre as notas, LG Q6 como banco, ferramentas via n8n e autoaprendizado. O MVP termina quando o ciclo **gravou → sincronizou → virou nota → limpou o celular** funciona do começo ao fim.

## 3. Fluxo completo

1. No celular, o usuário abre o app e aperta o botão. O áudio é gravado e salvo na pasta `audios`.
2. Ao chegar em casa, o Syncthing sincroniza a pasta `audios` do celular para o PC.
3. O Processador detecta os arquivos novos, transcreve, organiza e salva a nota em Markdown.
4. Se deu certo, ele cria um arquivo de confirmação na pasta `confirmacoes`, que volta para o celular.
5. O app do celular vê que há áudios com confirmação e oferece: **"N áudios já foram transcritos. Mover para o backup?"**
6. O usuário confirma. Os áudios vão para o backup local do celular (não são apagados de vez).
7. Quando quiser, o usuário abre a tela de Backup e limpa o que não precisa mais.

## 4. Estrutura de pastas

No celular, uma única pasta `Robin` (escolhida uma vez pelo usuário na primeira abertura, com acesso via Storage Access Framework):

- `Robin/audios/` — gravações (sincroniza celular → PC)
- `Robin/confirmacoes/` — confirmações vindas do PC (sincroniza PC → celular)
- `Robin/backup/` — áudios já transcritos e "apagados" (fica só no celular, **não** sincroniza)

No PC:

- `Robin/audios/` — recebe os áudios
- `Robin/confirmacoes/` — onde o Processador escreve as confirmações
- `Robin/notas/` — notas finais em Markdown (compatível com Obsidian)
- `Robin/dados/` — banco SQLite, logs e configuração

## 5. Contrato entre os apps

**Nome dos áudios:** `AAAA-MM-DD_HH-MM-SS.m4a` (ex.: `2026-12-14_15-32-08.m4a`).

**Arquivo parcial:** enquanto grava, o app usa a extensão `.part` e só renomeia para `.m4a` quando termina. Assim nada é sincronizado ou processado pela metade. O Syncthing ignora `*.part` (via `.stignore`) e o Processador também.

**Confirmação:** para cada áudio processado, o PC cria `AAAA-MM-DD_HH-MM-SS.done.json` em `confirmacoes/`:

- `audio`: nome do arquivo de áudio
- `status`: `ok` ou `erro`
- `processado_em`: data e hora
- `nota`: caminho relativo da nota gerada
- `mensagem`: texto curto em caso de erro

**Regra de ouro:** o celular só oferece mover para o backup áudios cuja confirmação tenha `status: ok`. Áudios com erro ou sem confirmação ficam intocados.

## 6. App do celular — Robin Gravador

**Stack**

- Android nativo, **Kotlin** com **Jetpack Compose** e **Material 3** (tema totalmente customizado, ver seção 8).
- Gravação com `MediaRecorder` (ou `AudioRecord` + encoder), em **m4a/AAC**, mono, 16 kHz a 22 kHz, cerca de 64 kbps. Qualidade suficiente para voz e arquivos pequenos.
- **Serviço em primeiro plano** (`foregroundServiceType="microphone"`) com notificação "Gravando…", para a gravação sobreviver ao bloqueio de tela e à troca de app.
- Acesso à pasta via **Storage Access Framework** (`DocumentFile`), com a permissão persistida, para gravar, ler confirmações, mover e apagar sem depender de acesso total ao armazenamento.
- Estado simples com `ViewModel` + `StateFlow`. Sem banco de dados: a fonte da verdade são os arquivos nas pastas.
- Permissões: microfone, notificações. Nenhuma permissão de internet é necessária.
- Mínimo: Android 10 (API 29). Alvo: o mais recente estável.

**Telas**

- **Gravar (início):** botão circular grande no centro, cronômetro, e abaixo a lista curta das gravações de hoje. Um toque inicia, outro toque para.
- **Gravações:** lista com data, duração e um selo discreto: *Aguardando o PC* ou *Transcrito*.
- **Limpeza (aparece como cartão no início quando há o que limpar):** "N áudios já foram transcritos (X MB). Mover para o backup?" com **Mover** e **Manter**.
- **Backup:** lista dos áudios guardados, espaço total ocupado, botão **Restaurar** por item e **Limpar backup** (com confirmação clara, mostrando quantos arquivos e quantos MB serão apagados para sempre).
- **Ajustes:** escolher a pasta Robin, qualidade do áudio, tema claro/escuro/automático.

**Regras de segurança**

- Nunca mover ou apagar sem confirmação do usuário.
- Nunca mover áudio sem confirmação `ok` do PC.
- Gravar sempre em `.part` e renomear só ao finalizar; se o app for encerrado no meio, o `.part` é recuperado na próxima abertura.
- Mostrar um aviso se o espaço livre estiver baixo antes de gravar.

## 7. App do PC — Robin Processador

**Stack**

- **Python 3.11+** no Windows, em ambiente virtual.
- **watchdog** para vigiar a pasta `audios` (e uma varredura na inicialização, para pegar o que chegou com o app fechado).
- **faster-whisper** para transcrição local em português. Modelo `medium` ou `large-v3` conforme a GPU; configurável. Com `vad_filter` ativado para ignorar silêncio.
- **Organização do texto por LLM**, configurável por arquivo: Ollama local (modelo maior que os testados no celular) ou Freellmapi como alternativa. A troca de provedor não deve exigir mexer no código.
- **SQLite** para registrar cada áudio (nome, hash, status, datas, erro). Garante que nada seja processado duas vezes e permite reprocessar o que falhou.
- Configuração em `config.toml` (pastas, modelo, provedor de LLM, idioma).
- Interface mínima: **ícone na bandeja do sistema** (pystray) com notificação ao concluir e acesso rápido a abrir a pasta de notas e ver o log. Uma janela só entra depois, se fizer falta.
- Logs em arquivo com rotação.

**Pipeline por áudio**

1. Espera o arquivo estabilizar (tamanho parado por alguns segundos).
2. Calcula o hash e confere no SQLite.
3. Transcreve.
4. Envia a transcrição ao LLM com um prompt fixo para organizar.
5. Salva a nota em Markdown.
6. Cria o `.done.json` em `confirmacoes/` (`ok` ou `erro`).
7. Em caso de erro, tenta de novo algumas vezes e registra no log, sem derrubar o app.

**Formato da nota (Markdown)**

- Cabeçalho com data, hora e duração do áudio, e o nome do arquivo original.
- **Resumo** em poucas linhas.
- **Decisões**, **Pendências**, **Sugestões** e **Hipóteses** (o LLM deve separar o que foi dito do que é suposição).
- **Transcrição completa** ao final, sem cortes.
- Se uma seção não tiver conteúdo, ela é omitida, e o LLM não inventa nada.

**Regras de segurança**

- Nunca apagar áudios originais no PC; o PC guarda a cópia (por isso o "Ignore Delete" no Syncthing).
- Nunca marcar `ok` se a nota não foi salva com sucesso.
- A transcrição bruta é sempre preservada na nota, mesmo que a organização pelo LLM falhe (nesse caso a nota sai só com a transcrição e o status registra o aviso).

## 8. Estilo visual — cozy e minimalista

A sensação desejada é a de um caderno quente numa tarde calma: pouco, macio e sem pressa.

**Cores (modo claro)**

- Fundo: creme `#FAF6F0`
- Superfícies/cartões: `#F2EBE1`
- Texto: marrom-grafite `#3B332E`, texto secundário `#8A7F76`
- Destaque: terracota suave `#C97B4A`
- Apoio: verde-sálvia `#8A9A7B` (usado para "transcrito" e confirmações)

**Cores (modo escuro)**

- Fundo: `#211C19`, superfícies `#2B2521`, texto `#EFE6DA`, mesmos destaques levemente mais claros. Sem preto puro nem branco puro.

**Forma e movimento**

- Cantos bem arredondados (20 a 28 dp), sombras quase inexistentes (elevação tonal em vez de sombra).
- Muito espaço em branco, poucos elementos por tela, um único destaque principal por vez.
- O botão de gravar é grande e redondo. Em repouso, terracota; gravando, ele "respira" (pulso lento, em torno de 4 s). Nada de vermelho de alerta.
- Animações curtas e suaves; nada que pisque.

**Tipografia**

- Interface: uma sans arredondada e amigável (Nunito ou Quicksand).
- Leitura de notas e textos longos no PC: uma serifada calma (Lora). No máximo duas fontes.

**Ícone e identidade**

- Ícone simples, de traço único: uma flor de poucas pétalas (um aceno discreto ao nome Robin). Sem ornamentos.

**Tom dos textos**

- Português, curto e caloroso, com um humor seco e leve, sem exagero. Exemplos: tela vazia — "Nada gravado ainda. O silêncio também é uma forma de arquivo."; limpeza — "Estes áudios já viraram texto. Posso guardá-los no backup?"
- Mensagens de erro claras e sem culpa: dizem o que aconteceu e o que fazer.

## 9. Ambiente e fluxo de desenvolvimento

- **Ferramenta:** OpenBot, com modelos de IA variados (o modelo pode mudar de uma sessão para outra), por módulos pequenos, um de cada vez. Como o modelo não é fixo, cada prompt deve ser explícito: passos numerados, regras do que não fazer e critério de aceite verificável.
- **Repositório:** um único repositório Git com `mobile/` (app Android), `pc/` (processador) e `docs/` (este documento e o contrato de arquivos). Commits a cada módulo funcionando.
- **Regras para o agente:** manter na raiz um arquivo de instruções do projeto com os princípios da seção 1, a estrutura de pastas e o contrato da seção 5, para que cada sessão comece com o mesmo contexto. Antes de escrever código, o agente apresenta um plano e espera aprovação; ao terminar, mostra a saída real dos testes de aceite.
- **Sincronização:** Syncthing nos dois lados (no Android, uma versão mantida pela comunidade, já que o app oficial foi descontinuado; vale conferir a versão atual antes de instalar).
  - Pasta `audios`: celular envia, PC recebe, com **Ignore Delete** ativado no PC.
  - Pasta `confirmacoes`: PC envia, celular recebe.
  - `backup` fica fora da sincronização.
  - `.stignore` com `*.part`.
- **Testes:** um conjunto pequeno de áudios de exemplo (reunião, conversa solta, áudio curto, áudio com ruído) guardado em `docs/amostras/` para validar o Processador sem depender do celular.

## 10. Marcos e critérios de aceite

1. **Processador funcionando com áudios de teste.** Critério: colocar um áudio em `audios/` gera a nota correta e o `.done.json`; reprocessar não duplica; um áudio corrompido gera `erro` sem derrubar o app.
2. **Gravador funcionando.** Critério: gravar 30 minutos com a tela bloqueada sem perder nada; arquivos aparecem na pasta com o nome certo.
3. **Sincronização ponta a ponta.** Critério: gravar no celular, chegar ao Wi-Fi de casa e ver a nota pronta no PC sem tocar em nada além do botão.
4. **Limpeza com backup.** Critério: o cartão de limpeza só aparece para áudios com confirmação `ok`; mover para o backup funciona; restaurar funciona; limpar backup apaga de verdade apenas após confirmação.
5. **Acabamento cozy.** Tema claro e escuro, animação do botão, textos finais e ícone.

Com o marco 4 concluído, o MVP está pronto. Tudo da seção 2 volta ao roadmap do Robin a partir dali.

## 11. Prompt do marco 1 (Processador)

Este é o prompt para o agente construir o Robin Processador. Salve este documento no repositório como `docs/especificacao.md` antes de usá-lo, porque o prompt aponta para as seções 4, 5 e 7.

```text
Você vai construir o "Robin Processador", um app em Python para Windows.
Leia primeiro o arquivo docs/especificacao.md (seções 4, 5 e 7). Ele é a
fonte da verdade. Não implemente nada do celular nem nada fora do escopo.

TAREFA (marco 1): processar áudios que aparecem em uma pasta.

Antes de escrever código, responda com um plano curto (estrutura de
arquivos e ordem dos passos) e espere eu aprovar.

Requisitos:
1. Python 3.11+, ambiente virtual, requirements.txt.
2. Estrutura: pc/robin_processador/ com módulos separados:
   config.py, banco.py (SQLite), transcricao.py, organizacao.py,
   notas.py, confirmacao.py, vigia.py, main.py.
3. config.toml com: pasta_audios, pasta_confirmacoes, pasta_notas,
   pasta_dados, modelo_whisper, idioma ("pt"), provedor_llm e suas opções.
4. Vigiar pasta_audios com watchdog e também varrer a pasta ao iniciar.
   Ignorar arquivos *.part. Só processar um arquivo depois que o tamanho
   ficar estável por alguns segundos.
5. Para cada .m4a novo: calcular hash, consultar o SQLite (não processar
   duas vezes), transcrever com faster-whisper em português com
   vad_filter, enviar a transcrição ao LLM para organizar, salvar a nota
   em Markdown e criar o arquivo AAAA-MM-DD_HH-MM-SS.done.json em
   pasta_confirmacoes (campos: audio, status, processado_em, nota, mensagem).
6. A nota segue o formato da seção 7: cabeçalho, Resumo, Decisões,
   Pendências, Sugestões, Hipóteses, Transcrição completa. Omitir seção
   vazia. O LLM não pode inventar conteúdo.
7. O módulo organizacao.py deve ter uma interface única, para trocar de
   provedor (Ollama local ou API compatível com OpenAI) só pelo config.
8. Se o LLM falhar, salvar a nota só com a transcrição e registrar aviso.
   Se tudo falhar, criar .done.json com status "erro". Nunca derrubar o app.
9. Nunca marcar "ok" sem a nota ter sido salva. Nunca apagar áudios.
10. Logs em arquivo com rotação.

NÃO faça: interface gráfica, ícone de bandeja, busca, RAG, TTS, nada de
celular. Não adicione bibliotecas além das necessárias.

Critério de aceite (rode você mesmo e mostre a saída):
- Colocar um áudio de teste em pasta_audios gera a nota e o .done.json.
- Reiniciar o app não reprocessa o mesmo áudio.
- Um arquivo corrompido gera .done.json com status "erro" e o app continua.
- Um arquivo .part é ignorado.

Ao terminar, faça um commit e liste o que ficou pendente.
```