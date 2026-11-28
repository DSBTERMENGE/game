"""Gerencia uma execução assistida por remessa em segundo plano."""

from threading import Lock, Thread
from uuid import uuid4

from .automacao_portal_cef import ErroAutomacaoPortalCef


class GerenciadorExecucaoAssistidaCef:
    def __init__(self):
        self._lock = Lock()
        self._execucoes = {}

    def iniciar(self, id_remessa: int, executor):
        with self._lock:
            if any(
                item["id_remessa"] == id_remessa and item["estado"] not in {"FALHOU", "ENCERRADA"}
                for item in self._execucoes.values()
            ):
                raise ErroAutomacaoPortalCef(
                    "EXECUCAO_JA_ATIVA", "Esta remessa já possui execução assistida ativa."
                )
            identificador = uuid4().hex
            self._execucoes[identificador] = {
                "id_execucao": identificador, "id_remessa": id_remessa,
                "estado": "INICIANDO", "erro": None,
            }
        Thread(
            target=self._executar, args=(identificador, executor), daemon=True,
            name=f"cef-assistida-{id_remessa}",
        ).start()
        return self.consultar(identificador)

    def _executar(self, identificador, executor):
        def notificar(estado, _resultado=None):
            with self._lock:
                self._execucoes[identificador]["estado"] = estado
        try:
            executor(notificar)
            with self._lock:
                if self._execucoes[identificador]["estado"] != "PRONTA_PARA_SALVAR_CARRINHO":
                    self._execucoes[identificador]["estado"] = "ENCERRADA"
        except Exception as erro:
            with self._lock:
                self._execucoes[identificador]["estado"] = "FALHOU"
                self._execucoes[identificador]["erro"] = str(erro)

    def consultar(self, identificador):
        with self._lock:
            if identificador not in self._execucoes:
                raise ErroAutomacaoPortalCef(
                    "EXECUCAO_NAO_ENCONTRADA", "A execução assistida não foi encontrada."
                )
            return dict(self._execucoes[identificador])
