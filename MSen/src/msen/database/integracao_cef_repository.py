"""Persistência do registro único de parâmetros atuais da Integração CEF."""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

import psycopg

from msen.services.integracao_cef import ParametrosIntegracaoCef, PrecoApostaCef


class ErroRepositorioIntegracaoCef(RuntimeError):
    def __init__(self, codigo: str, mensagem: str) -> None:
        super().__init__(mensagem)
        self.codigo = codigo


@dataclass(frozen=True, slots=True)
class ParametrosIntegracaoCefPersistidos:
    id_parametros: int
    url_portal: str
    valor_minimo_compra: Decimal | None
    limite_valor_operacao: Decimal | None
    limite_valor_diario: Decimal | None
    maximo_jogos_remessa: int
    tempo_espera_segundos: int
    maximo_tentativas: int
    fonte: str | None
    conferida_em: datetime | None
    modo_real_habilitado: bool
    atualizada_em: datetime
    precos: tuple[PrecoApostaCef, ...]


COLUNAS = (
    "id_parametros,url_portal,valor_minimo_compra,"
    "limite_valor_operacao,limite_valor_diario,maximo_jogos_remessa,"
    "tempo_espera_segundos,maximo_tentativas,fonte,conferida_em,"
    "modo_real_habilitado,atualizada_em"
)


class RepositorioIntegracaoCef:
    def __init__(self, conexao: psycopg.Connection) -> None:
        self._conexao = conexao

    @staticmethod
    def _montar(linha, precos) -> ParametrosIntegracaoCefPersistidos:
        return ParametrosIntegracaoCefPersistidos(*linha, tuple(precos))

    @staticmethod
    def _precos(cursor):
        cursor.execute(
            "SELECT quantidade_dezenas,valor_aposta FROM precos_apostas_integracao_cef "
            "WHERE id_parametros=1 ORDER BY quantidade_dezenas",
        )
        return tuple(PrecoApostaCef(*linha) for linha in cursor.fetchall())

    def consultar(self) -> ParametrosIntegracaoCefPersistidos | None:
        try:
            with self._conexao.transaction():
                with self._conexao.cursor() as cursor:
                    cursor.execute(
                        f"SELECT {COLUNAS} FROM parametros_integracao_cef WHERE id_parametros=1"
                    )
                    linha = cursor.fetchone()
                    return None if linha is None else self._montar(linha, self._precos(cursor))
        except psycopg.Error:
            raise ErroRepositorioIntegracaoCef("FALHA_CONSULTA", "Falha ao consultar parâmetros.") from None

    def salvar(self, dados: ParametrosIntegracaoCef) -> ParametrosIntegracaoCefPersistidos:
        try:
            with self._conexao.transaction():
                with self._conexao.cursor() as cursor:
                    cursor.execute(
                        "INSERT INTO parametros_integracao_cef "
                        "(id_parametros,url_portal,valor_minimo_compra,limite_valor_operacao,"
                        "limite_valor_diario,maximo_jogos_remessa,tempo_espera_segundos,"
                        "maximo_tentativas,fonte,conferida_em,modo_real_habilitado) "
                        "VALUES (1,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) "
                        "ON CONFLICT (id_parametros) DO UPDATE SET "
                        "url_portal=EXCLUDED.url_portal,valor_minimo_compra=EXCLUDED.valor_minimo_compra,"
                        "limite_valor_operacao=EXCLUDED.limite_valor_operacao,"
                        "limite_valor_diario=EXCLUDED.limite_valor_diario,"
                        "maximo_jogos_remessa=EXCLUDED.maximo_jogos_remessa,"
                        "tempo_espera_segundos=EXCLUDED.tempo_espera_segundos,"
                        "maximo_tentativas=EXCLUDED.maximo_tentativas,fonte=EXCLUDED.fonte,"
                        "conferida_em=EXCLUDED.conferida_em,"
                        "modo_real_habilitado=EXCLUDED.modo_real_habilitado,"
                        "atualizada_em=CURRENT_TIMESTAMP "
                        f"RETURNING {COLUNAS}",
                        (dados.url_portal, dados.valor_minimo_compra,
                         dados.limite_valor_operacao, dados.limite_valor_diario,
                         dados.maximo_jogos_remessa, dados.tempo_espera_segundos,
                         dados.maximo_tentativas, dados.fonte, dados.conferida_em,
                         dados.modo_real_habilitado),
                    )
                    linha = cursor.fetchone()
                    cursor.execute("DELETE FROM precos_apostas_integracao_cef WHERE id_parametros=1")
                    cursor.executemany(
                        "INSERT INTO precos_apostas_integracao_cef "
                        "(id_parametros,quantidade_dezenas,valor_aposta) VALUES (1,%s,%s)",
                        ((item.quantidade_dezenas, item.valor_aposta) for item in dados.precos),
                    )
                    return self._montar(linha, dados.precos)
        except psycopg.Error:
            raise ErroRepositorioIntegracaoCef("FALHA_SALVAMENTO", "Falha ao salvar parâmetros.") from None
