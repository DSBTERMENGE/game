from datetime import date, datetime, timezone
from decimal import Decimal
import unittest

from msen.api import criar_app
from msen.database.integracao_cef_repository import (
    ParametrosIntegracaoCefPersistidos,
    ErroRepositorioIntegracaoCef,
)
from msen.services.integracao_cef import (
    ErroParametrosIntegracaoCef,
    PrecoApostaCef,
    calcular_custo_concurso_integracao_cef,
    validar_parametros_integracao_cef,
)


def corpo(**alteracoes):
    dados = {
        "nome": "Parâmetros de teste",
        "ambiente": "SIMULADOR",
        "url_portal": "https://localhost/portal-simulado",
        "valor_minimo_compra": "30.00",
        "limite_valor_operacao": "500.00",
        "limite_valor_diario": "1000.00",
        "maximo_jogos_remessa": 50,
        "tempo_espera_segundos": 30,
        "maximo_tentativas": 3,
        "vigencia_inicio": "2026-11-25",
        "vigencia_fim": None,
        "fonte": "Ambiente local de teste",
        "conferida_em": None,
        "precos": [{"quantidade_dezenas": 6, "valor_aposta": "6.00"}],
    }
    dados.update(alteracoes)
    return dados


def persistida(identificador=1, ativa=False):
    agora = datetime(2026, 11, 25, 12, tzinfo=timezone.utc)
    return ConfiguracaoIntegracaoCefPersistida(
        identificador, "Parâmetros de teste", "SIMULADOR",
        "https://localhost/portal-simulado", Decimal("30.00"),
        Decimal("500.00"), Decimal("1000.00"), 50, 30, 3,
        date(2026, 11, 25), None, "Ambiente local de teste", None,
        ativa, agora, agora, (PrecoApostaCef(6, Decimal("6.00")),),
    )


@unittest.skip("Contrato versionado substituido pelo registro unico atual.")
class ValidacaoParametrosIntegracaoCefTest(unittest.TestCase):
    def test_valida_e_normaliza_configuracao(self):
        dados = validar_parametros_integracao_cef(corpo())
        self.assertEqual(Decimal("6.00"), dados.precos[0].valor_aposta)
        self.assertEqual(date(2026, 11, 25), dados.vigencia_inicio)

    def test_real_exige_conferencia_com_fuso(self):
        with self.assertRaises(ErroParametrosIntegracaoCef) as contexto:
            validar_parametros_integracao_cef(corpo(ambiente="REAL"))
        self.assertEqual("CONFIGURACAO_REAL_NAO_CONFERIDA", contexto.exception.codigo)

    def test_exige_preco_de_seis_dezenas_e_rejeita_duplicidade(self):
        casos = (
            ([{"quantidade_dezenas": 7, "valor_aposta": "42"}], "PRECO_SEIS_AUSENTE"),
            ([{"quantidade_dezenas": 6, "valor_aposta": "6"},
              {"quantidade_dezenas": 6, "valor_aposta": "7"}], "PRECO_DUPLICADO"),
        )
        for precos, codigo in casos:
            with self.subTest(codigo=codigo):
                with self.assertRaises(ErroParametrosIntegracaoCef) as contexto:
                    validar_parametros_integracao_cef(corpo(precos=precos))
                self.assertEqual(codigo, contexto.exception.codigo)

    def test_rejeita_url_limites_e_campos_desconhecidos(self):
        casos = (
            (corpo(url_portal="http://inseguro"), "URL_INVALIDA"),
            (corpo(limite_valor_operacao="1001", limite_valor_diario="1000"), "LIMITES_INVALIDOS"),
            (corpo(extra=True), "CAMPOS_DESCONHECIDOS"),
        )
        for dados, codigo in casos:
            with self.subTest(codigo=codigo):
                with self.assertRaises(ErroParametrosIntegracaoCef) as contexto:
                    validar_parametros_integracao_cef(dados)
                self.assertEqual(codigo, contexto.exception.codigo)


@unittest.skip("API versionada substituida pela consulta e atualizacao do registro unico.")
class ApiParametrosIntegracaoCefTest(unittest.TestCase):
    def setUp(self):
        self.criados = []
        self.ativados = []
        self.app = criar_app({
            "TESTING": True,
            "LISTAR_CONFIGURACOES_INTEGRACAO_CEF": lambda: (persistida(),),
            "CONSULTAR_CONFIGURACAO_INTEGRACAO_CEF": lambda identificador: persistida(identificador),
            "CRIAR_CONFIGURACAO_INTEGRACAO_CEF": self._criar,
            "ATIVAR_CONFIGURACAO_INTEGRACAO_CEF": self._ativar,
        })
        self.cliente = self.app.test_client()

    def _criar(self, dados):
        self.criados.append(dados)
        return persistida(2)

    def _ativar(self, identificador):
        self.ativados.append(identificador)
        return persistida(identificador, True)

    def test_lista_e_consulta_sem_perder_precos(self):
        lista = self.cliente.get("/api/integracao-cef/configuracoes")
        detalhe = self.cliente.get("/api/integracao-cef/configuracoes/1")
        self.assertEqual(200, lista.status_code)
        self.assertEqual("6.00", lista.json["configuracoes"][0]["precos"][0]["valor_aposta"])
        self.assertEqual(1, detalhe.json["configuracao"]["id_configuracao_integracao"])

    def test_cria_configuracao_versionada(self):
        resposta = self.cliente.post("/api/integracao-cef/configuracoes", json=corpo())
        self.assertEqual(201, resposta.status_code)
        self.assertEqual(1, len(self.criados))
        self.assertEqual(2, resposta.json["configuracao"]["id_configuracao_integracao"])

    def test_ativa_configuracao_explicitamente(self):
        resposta = self.cliente.post("/api/integracao-cef/configuracoes/3/ativacao")
        self.assertEqual(200, resposta.status_code)
        self.assertEqual([3], self.ativados)
        self.assertTrue(resposta.json["configuracao"]["ativa"])

    def test_rejeita_entrada_invalida(self):
        resposta = self.cliente.post(
            "/api/integracao-cef/configuracoes", json=corpo(url_portal="invalida")
        )
        self.assertEqual(400, resposta.status_code)
        self.assertEqual("URL_INVALIDA", resposta.json["erro"]["codigo"])

    def test_configuracao_ausente_retorna_404_sem_vazar_detalhes(self):
        def ausente(_identificador):
            raise ErroRepositorioIntegracaoCef("CONFIGURACAO_NAO_ENCONTRADA", "SQL privado")
        self.app.config["CONSULTAR_CONFIGURACAO_INTEGRACAO_CEF"] = ausente
        resposta = self.cliente.get("/api/integracao-cef/configuracoes/999")
        self.assertEqual(404, resposta.status_code)
        self.assertNotIn("SQL privado", resposta.get_data(as_text=True))


def corpo_atual(**alteracoes):
    dados = {
        "url_portal": "https://localhost/portal-simulado",
        "valor_minimo_compra": "30.00",
        "limite_valor_operacao": "500.00",
        "limite_valor_diario": "1000.00",
        "maximo_jogos_remessa": 50,
        "tempo_espera_segundos": 30,
        "maximo_tentativas": 3,
        "fonte": "Ambiente local de teste",
        "conferida_em": None,
        "modo_real_habilitado": False,
        "precos": [{"quantidade_dezenas": 6, "valor_aposta": "6.00"}],
    }
    dados.update(alteracoes)
    return dados


def parametros_persistidos():
    agora = datetime(2026, 11, 25, 12, tzinfo=timezone.utc)
    return ParametrosIntegracaoCefPersistidos(
        1, "https://localhost/portal-simulado", Decimal("30.00"),
        Decimal("500.00"), Decimal("1000.00"), 50, 30, 3,
        "Ambiente local de teste", None, False, agora,
        (PrecoApostaCef(6, Decimal("6.00")),),
    )


class ValidacaoParametrosAtuaisIntegracaoCefTest(unittest.TestCase):
    def test_valida_registro_unico_sem_nome_ou_vigencia(self):
        dados = validar_parametros_integracao_cef(corpo_atual())
        self.assertEqual(Decimal("6.00"), dados.precos[0].valor_aposta)
        self.assertFalse(dados.modo_real_habilitado)

    def test_modo_real_exige_conferencia(self):
        with self.assertRaises(ErroParametrosIntegracaoCef) as contexto:
            validar_parametros_integracao_cef(corpo_atual(modo_real_habilitado=True))
        self.assertEqual("PARAMETROS_NAO_CONFERIDOS", contexto.exception.codigo)

    def test_custo_concurso_divide_lote_real_em_envios_completos_e_parcial(self):
        parametros = validar_parametros_integracao_cef(corpo_atual())
        custo = calcular_custo_concurso_integracao_cef(120, parametros)
        self.assertEqual(2, custo["quantidade_envios_completos"])
        self.assertEqual(100, custo["combinacoes_envios_completos"])
        self.assertEqual(20, custo["combinacoes_avulsas"])
        self.assertEqual(1, custo["quantidade_envios_parciais"])
        self.assertEqual(3, custo["quantidade_total_envios"])
        self.assertEqual(Decimal("600.00"), custo["custo_envios_completos"])
        self.assertEqual(Decimal("120.00"), custo["custo_combinacoes_avulsas"])
        self.assertEqual(Decimal("720.00"), custo["custo_total_concurso"])

    def test_custo_concurso_nao_cria_envio_parcial_sem_resto(self):
        parametros = validar_parametros_integracao_cef(corpo_atual())
        custo = calcular_custo_concurso_integracao_cef(100, parametros)
        self.assertEqual(2, custo["quantidade_envios_completos"])
        self.assertEqual(0, custo["combinacoes_avulsas"])
        self.assertEqual(0, custo["quantidade_envios_parciais"])
        self.assertEqual(2, custo["quantidade_total_envios"])


class ApiParametrosAtuaisIntegracaoCefTest(unittest.TestCase):
    def setUp(self):
        self.salvos = []
        self.app = criar_app({
            "TESTING": True,
            "CONSULTAR_PARAMETROS_INTEGRACAO_CEF": parametros_persistidos,
            "SALVAR_PARAMETROS_INTEGRACAO_CEF": self._salvar,
            "CALCULAR_CUSTO_CONCURSO_CEF": lambda id_lote: {
                "id_lote_jogos": id_lote,
                "numero_concurso_alvo": 3070,
                "quantidade_combinacoes": 120,
                "preco_jogo_seis_dezenas": Decimal("6.00"),
                "maximo_jogos_remessa": 50,
                "quantidade_envios_completos": 2,
                "combinacoes_envios_completos": 100,
                "combinacoes_avulsas": 20,
                "quantidade_envios_parciais": 1,
                "quantidade_total_envios": 3,
                "custo_unitario_envio_completo": Decimal("300.00"),
                "custo_envios_completos": Decimal("600.00"),
                "custo_combinacoes_avulsas": Decimal("120.00"),
                "custo_total_concurso": Decimal("720.00"),
            },
            "VALIDAR_PRE_ENVIO_CEF": lambda id_lote: {
                "pronto": True,
                "erros": [],
                "avisos": [],
                "conexao_testada": True,
                "concurso_alvo": 3070,
                "quantidade_enviada": 0,
                "quantidade_pendente": 120,
                "resumo": {
                    "id_lote_jogos": id_lote,
                    "numero_concurso_alvo": 3070,
                    "quantidade_combinacoes": 120,
                    "preco_jogo_seis_dezenas": Decimal("6.00"),
                    "maximo_jogos_remessa": 50,
                    "quantidade_envios_completos": 2,
                    "combinacoes_envios_completos": 100,
                    "combinacoes_avulsas": 20,
                    "quantidade_envios_parciais": 1,
                    "quantidade_total_envios": 3,
                    "custo_unitario_envio_completo": Decimal("300.00"),
                    "custo_envios_completos": Decimal("600.00"),
                    "custo_combinacoes_avulsas": Decimal("120.00"),
                    "custo_total_concurso": Decimal("720.00"),
                },
            },
        })
        self.cliente = self.app.test_client()

    def _salvar(self, dados):
        self.salvos.append(dados)
        return parametros_persistidos()

    def test_consulta_registro_unico(self):
        resposta = self.cliente.get("/api/integracao-cef/parametros")
        self.assertEqual(200, resposta.status_code)
        self.assertEqual(1, resposta.json["parametros"]["id_parametros"])
        self.assertEqual("6.00", resposta.json["parametros"]["precos"][0]["valor_aposta"])

    def test_atualiza_o_mesmo_registro(self):
        resposta = self.cliente.put("/api/integracao-cef/parametros", json=corpo_atual())
        self.assertEqual(200, resposta.status_code)
        self.assertEqual(1, len(self.salvos))
        self.assertEqual(1, resposta.json["parametros"]["id_parametros"])

    def test_rejeita_entrada_invalida(self):
        resposta = self.cliente.put(
            "/api/integracao-cef/parametros", json=corpo_atual(url_portal="invalida")
        )
        self.assertEqual(400, resposta.status_code)
        self.assertEqual("URL_INVALIDA", resposta.json["erro"]["codigo"])

    def test_calcula_custo_com_quantidade_real_do_lote(self):
        resposta = self.cliente.get("/api/integracao-cef/lotes/8/custo")
        self.assertEqual(200, resposta.status_code)
        self.assertEqual(120, resposta.json["custo"]["quantidade_combinacoes"])
        self.assertEqual(20, resposta.json["custo"]["combinacoes_avulsas"])
        self.assertEqual("720.00", resposta.json["custo"]["custo_total_concurso"])

    def test_pre_validacao_retorna_erros_estruturados_e_resumo(self):
        resposta = self.cliente.post(
            "/api/integracao-cef/lotes/8/envio/validacao"
        )
        self.assertEqual(200, resposta.status_code)
        self.assertTrue(resposta.json["validacao"]["pronto"])
        self.assertEqual([], resposta.json["validacao"]["erros"])
        self.assertEqual(
            "720.00",
            resposta.json["validacao"]["resumo"]["custo_total_concurso"],
        )


if __name__ == "__main__":
    unittest.main()
