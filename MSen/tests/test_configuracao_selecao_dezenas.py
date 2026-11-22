from decimal import Decimal
import unittest

from msen.services.configuracao_selecao_dezenas import (
    ConfiguracaoSelecaoDezenas,
    configuracao_selecao_inicial,
)


class ConfiguracaoSelecaoDezenasTest(unittest.TestCase):
    def test_configuracao_inicial_obedece_ao_contrato(self) -> None:
        configuracao = configuracao_selecao_inicial()

        self.assertEqual(configuracao.fator_k, Decimal("1.000000"))
        self.assertEqual(configuracao.fator_j, Decimal("0.000000"))
        self.assertEqual(configuracao.nome, "Config: k=1,00; j=0,00")
        self.assertEqual(configuracao.observacao, "")
        self.assertNotIn("horizonte_concursos", configuracao.conteudo_assinavel())
        self.assertRegex(configuracao.assinatura_sha256, r"^[0-9a-f]{64}$")

    def test_assinatura_e_deterministica_e_sensivel_a_configuracao(self) -> None:
        primeira = configuracao_selecao_inicial()
        repetida = configuracao_selecao_inicial()
        alterada = ConfiguracaoSelecaoDezenas(
            nome=primeira.nome,
            fator_k=Decimal("0.750000"),
            fator_j=Decimal("0.000000"),
            observacao="outra observação",
        )

        self.assertEqual(primeira.assinatura_sha256, repetida.assinatura_sha256)
        self.assertNotEqual(primeira.assinatura_sha256, alterada.assinatura_sha256)

    def test_nome_e_gerado_e_nao_participa_da_identidade(self) -> None:
        primeira = ConfiguracaoSelecaoDezenas(
            nome="ignorado", fator_k=Decimal("0.400001"),
            fator_j=Decimal("-0.1"), observacao="primeira",
        )
        segunda = ConfiguracaoSelecaoDezenas(
            nome="outro", fator_k=Decimal("0.400001"),
            fator_j=Decimal("-0.100000"), observacao="segunda",
        )

        self.assertEqual(primeira.nome, "Config: k=0,400001; j=-0,10")
        self.assertEqual(primeira.nome, segunda.nome)
        self.assertEqual(primeira.assinatura_sha256, segunda.assinatura_sha256)

    def test_assinatura_ignora_diferencas_apenas_na_escala_decimal(self) -> None:
        inteira = ConfiguracaoSelecaoDezenas(
            nome="Teste", fator_k=Decimal("1"), fator_j=Decimal("0"),
            observacao="",
        )
        seis_casas = ConfiguracaoSelecaoDezenas(
            nome="Teste", fator_k=Decimal("1.000000"),
            fator_j=Decimal("0.000000"), observacao="",
        )

        self.assertEqual(Decimal("1.000000"), inteira.fator_k)
        self.assertEqual(Decimal("0.000000"), inteira.fator_j)
        self.assertEqual(inteira.assinatura_sha256, seis_casas.assinatura_sha256)

    def test_rejeita_parametros_fora_do_contrato(self) -> None:
        base = dict(
            nome="Teste", fator_k=Decimal("0.5"), fator_j=Decimal("0"),
            observacao="",
        )
        casos = (
            {"fator_k": Decimal("0")},
            {"fator_k": Decimal("1.1")},
            {"fator_j": Decimal("0.6")},
            {"observacao": "x" * 1001},
        )
        for alteracoes in casos:
            with self.subTest(alteracoes=alteracoes), self.assertRaises(ValueError):
                ConfiguracaoSelecaoDezenas(**(base | alteracoes))


if __name__ == "__main__":
    unittest.main()
