"""Vigia a pasta de áudios (T2).

Entrega uma fila com caminhos .m4a novos e estáveis para o pipeline:
- varredura completa na inicialização (pega o que chegou com o app fechado);
- watchdog (watchdog.observers) para arquivos criados/renomeados/modificados;
- ignora *.part, arquivos ocultos/temporários e tudo que não termina em .m4a;
- só libera o arquivo depois do tamanho ficar estável
  (3 leituras iguais com ~2 s de intervalo).

O módulo não bloqueia: `iniciar()` devolve o controle e alimenta a fila
em threads de fundo. Quem consome a fila é o main.py.
"""
import logging
import os
import threading
from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer

log = logging.getLogger("robin.vigia")

# Estabilidade: 3 leituras de tamanho igual, espaçadas pelo intervalo.
LEITURAS_ESTAVEIS = 3
INTERVALO_S = 2.0


def _eh_audio_valido(caminho):
    """Só .m4a, ignorando .part, ocultos e temporários (Syncthing/sistema)."""
    nome = os.path.basename(caminho)
    if nome.startswith((".", "~")) or nome.lower().endswith(".part"):
        return False
    return nome.lower().endswith(".m4a")


class _Coletor(FileSystemEventHandler):
    """Repassa eventos do watchdog para o vigia."""

    def __init__(self, vigia):
        self.vigia = vigia

    def on_created(self, evento):
        if not evento.is_directory:
            self.vigia._coletar(evento.src_path)

    def on_moved(self, evento):
        # Syncthing e apps costumam renomear o temporário para o nome final.
        if not evento.is_directory:
            self.vigia._coletar(evento.dest_path)

    def on_modified(self, evento):
        if not evento.is_directory:
            self.vigia._coletar(evento.src_path)


class Vigia:
    def __init__(self, pasta_audios, fila_saida, leituras=LEITURAS_ESTAVEIS, intervalo=INTERVALO_S):
        self.pasta = pasta_audios
        self.fila_saida = fila_saida  # queue.Queue de caminhos .m4a estáveis
        self.leituras = leituras
        self.intervalo = intervalo
        self._candidatos = {}   # caminho -> [leituras_restantes, ultimo_tamanho]
        self._liberados = set() # já entregues na fila (evita duplicar evento)
        self._trava = threading.Lock()
        self._encerrar = threading.Event()
        self._thread_estabilidade = None
        self._observador = None

    # ---- coleta -----------------------------------------------------------
    def _coletar(self, caminho):
        if not _eh_audio_valido(caminho):
            return
        with self._trava:
            if caminho in self._candidatos or caminho in self._liberados:
                return
            try:
                tamanho = os.path.getsize(caminho)
            except OSError:
                return
            self._candidatos[caminho] = [self.leituras, tamanho]
        log.info("Novo candidato: %s (aguardando estabilidade)", os.path.basename(caminho))

    def varredura_inicial(self):
        """Coloca na fila os .m4a que já estavam na pasta antes de iniciar."""
        encontrados = 0
        for nome in sorted(os.listdir(self.pasta)):
            caminho = os.path.join(self.pasta, nome)
            if os.path.isfile(caminho) and _eh_audio_valido(caminho):
                self._coletar(caminho)
                encontrados += 1
        if encontrados:
            log.info("Varredura inicial: %d áudio(s) .m4a encontrado(s)", encontrados)
        return encontrados

    # ---- estabilidade -----------------------------------------------------
    def _laco_estabilidade(self):
        while not self._encerrar.wait(self.intervalo):
            with self._trava:
                itens = list(self._candidatos.items())
            for caminho, estado in itens:
                faltam, tamanho = estado
                if not os.path.isfile(caminho):
                    with self._trava:
                        self._candidatos.pop(caminho, None)
                    continue
                try:
                    tamanho_atual = os.path.getsize(caminho)
                except OSError:
                    with self._trava:
                        self._candidatos.pop(caminho, None)
                    continue
                if tamanho_atual != tamanho:
                    # Ainda está sendo escrito: recomeça a contagem.
                    with self._trava:
                        self._candidatos[caminho] = [self.leituras, tamanho_atual]
                    continue
                faltam -= 1
                if faltam <= 0:
                    with self._trava:
                        self._candidatos.pop(caminho, None)
                        self._liberados.add(caminho)
                    log.info("Arquivo estável: %s", os.path.basename(caminho))
                    self.fila_saida.put(caminho)
                else:
                    with self._trava:
                        self._candidatos[caminho] = [faltam, tamanho_atual]

    # ---- ciclo de vida ----------------------------------------------------
    def iniciar(self):
        os.makedirs(self.pasta, exist_ok=True)
        self.varredura_inicial()
        self._thread_estabilidade = threading.Thread(
            target=self._laco_estabilidade, name="robin-vigia-estabilidade", daemon=True
        )
        self._thread_estabilidade.start()
        self._observador = Observer()
        self._observador.schedule(_Coletor(self), self.pasta, recursive=False)
        self._observador.start()
        log.info("Vigiando %s", self.pasta)

    def parar(self):
        self._encerrar.set()
        if self._observador is not None:
            self._observador.stop()
            self._observador.join(timeout=5)
        if self._thread_estabilidade is not None:
            self._thread_estabilidade.join(timeout=5)
        log.info("Vigia parado.")
