"""Execução sequencial e segura dos grupos de apostas da CEF."""

from threading import Lock, Thread
from uuid import uuid4

from .automacao_portal_cef import ErroAutomacaoPortalCef


class GerenciadorEnvioApostasCef:
    def __init__(self):
        self._lock = Lock()
        self._execucoes = {}
        self._contextos = {}

    def iniciar(self, id_lote: int, grupos, executor):
        grupos = tuple(grupos)
        if not grupos:
            raise ErroAutomacaoPortalCef(
                "SEM_GRUPOS_PENDENTES", "Não existem grupos pendentes para envio."
            )
        with self._lock:
            if any(
                item["id_lote"] == id_lote
                and item["estado"] not in {"FALHOU", "CONCLUIDA"}
                for item in self._execucoes.values()
            ):
                raise ErroAutomacaoPortalCef(
                    "ENVIO_JA_ATIVO", "Este lote já possui um envio em andamento."
                )
            identificador = uuid4().hex
            self._execucoes[identificador] = {
                "id_execucao": identificador,
                "id_lote": id_lote,
                "estado": "INICIANDO",
                "etapa": "Preparando o primeiro grupo",
                "grupos_concluidos": 0,
                "total_grupos": len(grupos),
                "grupo_atual": 1,
                "erro": None,
            }
            self._contextos[identificador] = {
                "grupos": grupos, "executor": executor, "indice_pendente": 0,
            }
        Thread(
            target=self._executar,
            args=(identificador, 0),
            daemon=True,
            name=f"cef-envio-{id_lote}",
        ).start()
        return self.consultar(identificador)

    def _executar(self, identificador, inicio):
        with self._lock:
            contexto = self._contextos[identificador]
            grupos = contexto["grupos"]
            executor = contexto["executor"]
        try:
            for posicao in range(inicio, len(grupos)):
                indice = posicao + 1
                grupo = grupos[posicao]
                with self._lock:
                    contexto["indice_pendente"] = posicao
                self._atualizar(
                    identificador,
                    estado="PROCESSANDO_GRUPO",
                    etapa=f"Processando grupo {indice} de {len(grupos)}",
                    grupo_atual=indice,
                )

                def notificar(estado, _resultado=None):
                    self._atualizar(
                        identificador,
                        estado=estado,
                        etapa=self._descricao(estado, indice, len(grupos)),
                    )

                resultado = executor(grupo, notificar)
                if not isinstance(resultado, dict) or not resultado.get("confirmado"):
                    self._atualizar(
                        identificador,
                        estado="AGUARDANDO_CONFIRMACAO_CEF",
                        etapa=(
                            f"Grupo {indice} preenchido; aguardando identificação "
                            "e confirmação reais da CEF"
                        ),
                    )
                    return
                self._atualizar(
                    identificador,
                    grupos_concluidos=indice,
                    etapa=f"Grupo {indice} confirmado pela CEF",
                )
            self._atualizar(
                identificador,
                estado="CONCLUIDA",
                etapa="Todos os grupos foram confirmados pela CEF",
                grupo_atual=len(grupos),
            )
        except Exception as erro:
            self._atualizar(
                identificador,
                estado="FALHOU",
                etapa="Processamento interrompido com segurança",
                erro=str(erro),
            )

    def confirmar_grupo(self, identificador, confirmacao, registrador):
        with self._lock:
            if identificador not in self._execucoes:
                raise ErroAutomacaoPortalCef(
                    "EXECUCAO_NAO_ENCONTRADA", "A execução de envio não foi encontrada."
                )
            execucao = self._execucoes[identificador]
            if execucao["estado"] != "AGUARDANDO_CONFIRMACAO_CEF":
                raise ErroAutomacaoPortalCef(
                    "CONFIRMACAO_FORA_DE_ETAPA",
                    "O grupo atual ainda não está aguardando confirmação da CEF.",
                )
            contexto = self._contextos[identificador]
            posicao = contexto["indice_pendente"]
            grupo = contexto["grupos"][posicao]
        registrador(grupo, confirmacao)
        concluidos = posicao + 1
        if concluidos >= len(contexto["grupos"]):
            self._atualizar(
                identificador,
                estado="CONCLUIDA",
                etapa="Todos os grupos foram confirmados pela CEF",
                grupos_concluidos=concluidos,
                grupo_atual=concluidos,
            )
        else:
            self._atualizar(
                identificador,
                estado="RETOMANDO",
                etapa=f"Confirmação gravada; preparando grupo {concluidos + 1}",
                grupos_concluidos=concluidos,
                grupo_atual=concluidos + 1,
            )
            Thread(
                target=self._executar,
                args=(identificador, concluidos),
                daemon=True,
                name=f"cef-envio-retomada-{execucao['id_lote']}",
            ).start()
        return self.consultar(identificador)

    def grupo_pendente(self, identificador):
        with self._lock:
            if identificador not in self._execucoes:
                raise ErroAutomacaoPortalCef(
                    "EXECUCAO_NAO_ENCONTRADA", "A execução de envio não foi encontrada."
                )
            contexto = self._contextos[identificador]
            return contexto["grupos"][contexto["indice_pendente"]]

    @staticmethod
    def _descricao(estado, atual, total):
        descricoes = {
            "ABRINDO_PORTAL": "Abrindo o portal oficial",
            "AGUARDANDO_VOLANTE_MEGA_SENA": "Aguardando o volante da Mega-Sena",
            "PREENCHENDO_CARRINHO": f"Preenchendo grupo {atual} de {total}",
            "PRONTA_PARA_SALVAR_CARRINHO": "Aguardando revisão e confirmação no portal",
        }
        return descricoes.get(estado, estado.replace("_", " ").title())

    def _atualizar(self, identificador, **campos):
        with self._lock:
            self._execucoes[identificador].update(campos)

    def consultar(self, identificador):
        with self._lock:
            if identificador not in self._execucoes:
                raise ErroAutomacaoPortalCef(
                    "EXECUCAO_NAO_ENCONTRADA", "A execução de envio não foi encontrada."
                )
            return dict(self._execucoes[identificador])
