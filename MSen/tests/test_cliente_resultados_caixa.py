from datetime import date
from urllib.error import URLError
import unittest

from msen.services.cliente_resultados_caixa import (
    ClienteResultadosCaixa,
    ErroConsultaResultadosCaixa,
    interpretar_concurso_caixa,
)


def resposta(numero=3091, *, ultimo=True):
    return {
        "numero": numero,
        "dataApuracao": "26/11/2026",
        "listaDezenas": ["04", "19", "22", "23", "28", "37"],
        "ultimoConcurso": ultimo,
        "numeroConcursoAnterior": numero - 1,
        "numeroConcursoProximo": numero + 1,
        "dataProximoConcurso": "29/11/2026",
        "indicadorConcursoEspecial": 1,
    }


class InterpretacaoConcursoCaixaTest(unittest.TestCase):
    def test_converte_resposta_oficial_para_modelo_validado(self):
        item = interpretar_concurso_caixa(resposta(), exigir_ultimo=True)
        self.assertEqual(3091, item.resultado.numero_ap)
        self.assertEqual(date(2026, 11, 26), item.resultado.data_resultado)
        self.assertEqual((4, 19, 22, 23, 28, 37), item.resultado.resultados)
        self.assertEqual(3092, item.numero_proximo_concurso)
        self.assertEqual(date(2026, 11, 29), item.data_proximo_concurso)

    def test_rejeita_concurso_diferente_do_solicitado(self):
        with self.assertRaises(ErroConsultaResultadosCaixa) as contexto:
            interpretar_concurso_caixa(resposta(3090, ultimo=False), numero_esperado=3089)
        self.assertEqual("CONCURSO_CAIXA_DIVERGENTE", contexto.exception.codigo)

    def test_rejeita_dezenas_incompletas(self):
        dados = resposta()
        dados["listaDezenas"] = ["01", "02"]
        with self.assertRaises(ErroConsultaResultadosCaixa) as contexto:
            interpretar_concurso_caixa(dados)
        self.assertEqual("RESPOSTA_CAIXA_INVALIDA", contexto.exception.codigo)

    def test_ultimo_exige_proximo_concurso_e_data(self):
        dados = resposta()
        dados["dataProximoConcurso"] = None
        with self.assertRaises(ErroConsultaResultadosCaixa) as contexto:
            interpretar_concurso_caixa(dados, exigir_ultimo=True)
        self.assertEqual("PROXIMO_CONCURSO_AUSENTE", contexto.exception.codigo)


class ClienteResultadosCaixaTest(unittest.TestCase):
    def test_monta_url_do_concurso_especifico(self):
        chamadas = []

        def transportar(url, timeout):
            chamadas.append((url, timeout))
            return resposta(2750, ultimo=False)

        item = ClienteResultadosCaixa(
            transporte=transportar, timeout=7, maximo_tentativas=1
        ).obter_concurso(2750)
        self.assertEqual(2750, item.resultado.numero_ap)
        self.assertEqual(
            [("https://servicebus2.caixa.gov.br/portaldeloterias/api/megasena/2750", 7)],
            chamadas,
        )

    def test_repete_falha_transitoria_antes_do_sucesso(self):
        chamadas = []
        esperas = []

        def transportar(_url, _timeout):
            chamadas.append(1)
            if len(chamadas) < 3:
                raise URLError("indisponível")
            return resposta()

        item = ClienteResultadosCaixa(
            transporte=transportar,
            maximo_tentativas=3,
            espera_entre_tentativas=0.25,
            aguardar=esperas.append,
        ).obter_ultimo_concurso()
        self.assertEqual(3091, item.resultado.numero_ap)
        self.assertEqual([0.25, 0.5], esperas)

    def test_converte_falha_persistente_em_erro_de_dominio(self):
        def falhar(_url, _timeout):
            raise TimeoutError

        with self.assertRaises(ErroConsultaResultadosCaixa) as contexto:
            ClienteResultadosCaixa(
                transporte=falhar, maximo_tentativas=2, aguardar=lambda _valor: None
            ).obter_ultimo_concurso()
        self.assertEqual("CAIXA_INDISPONIVEL", contexto.exception.codigo)


if __name__ == "__main__":
    unittest.main()
