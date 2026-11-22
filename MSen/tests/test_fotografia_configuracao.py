"""Testes da fotografia reproduzível da configuração do screener."""

from datetime import date, datetime
from decimal import Decimal
import json
import unittest

from msen.screener import (
    DefinicaoFamilia,
    DefinicaoFiltro,
    EnvelopeFotografia,
    ErroFotografia,
    criar_fotografia_configuracao,
    envelopar_fotografia,
    verificar_envelope_fotografia,
)


def _avaliador_nao_executado(_combinacao):
    raise AssertionError("A fotografia não deve executar filtros.")


class FotografiaConfiguracaoTests(unittest.TestCase):
    def setUp(self) -> None:
        self.familias = (
            DefinicaoFamilia(
                "GRAF", "Geometria", 2,
                (DefinicaoFiltro("AREA", "Área", 1, _avaliador_nao_executado),),
            ),
            DefinicaoFamilia(
                "EST", "Estatística", 1,
                (
                    DefinicaoFiltro("MEDIA", "Média", 2, _avaliador_nao_executado),
                    DefinicaoFiltro("SOMA", "Soma", 1, _avaliador_nao_executado),
                ),
            ),
        )
        self.parametros = {
            "AREA": {"faixa": [Decimal("4.5"), Decimal("30.0")]},
            "MEDIA": {"desvios": Decimal("1.0")},
            "SOMA": {"referencia": date(2026, 10, 28), "desvios": Decimal("1.0")},
        }

    def _fotografia(self, **alteracoes):
        dados = {
            "familias": self.familias,
            "parametros_filtros": self.parametros,
            "versoes_calculo": {"geometria": 2, "estatistica": 1},
            "modo": "experimental",
            "semente": 20261028,
            "limite_combinacoes": 5000,
            "data_fotografia": date(2026, 10, 29),
        }
        dados.update(alteracoes)
        return criar_fotografia_configuracao(**dados)

    def test_fotografa_ordem_parametros_e_versoes(self) -> None:
        envelope = envelopar_fotografia(self._fotografia())
        dados = json.loads(envelope.conteudo_json)
        self.assertEqual(["EST", "GRAF"], [item["codigo"] for item in dados["familias"]])
        self.assertEqual(["SOMA", "MEDIA"], [item["codigo"] for item in dados["familias"][0]["filtros"]])
        self.assertEqual("2026-10-28", dados["familias"][0]["filtros"][0]["parametros"]["referencia"])
        self.assertNotIn("grupos_padroes", dados)
        self.assertNotIn("limite_raridade", envelope.conteudo_json)
        self.assertEqual({"geometria": 2, "estatistica": 1}, dados["versoes_calculo"])
        self.assertTrue(verificar_envelope_fotografia(envelope))

    def test_mesmo_conteudo_logico_produz_checksum_identico(self) -> None:
        primeiro = envelopar_fotografia(self._fotografia())
        parametros = {
            "SOMA": {"desvios": Decimal("1.0"), "referencia": date(2026, 10, 28)},
            "AREA": {"faixa": (Decimal("4.5"), Decimal("30.0"))},
            "MEDIA": {"desvios": Decimal("1.0")},
        }
        segundo = envelopar_fotografia(self._fotografia(
            parametros_filtros=parametros,
            versoes_calculo={"estatistica": 1, "geometria": 2},
        ))
        self.assertEqual(primeiro, segundo)

    def test_alteracao_de_configuracao_muda_checksum(self) -> None:
        primeiro = envelopar_fotografia(self._fotografia())
        segundo = envelopar_fotografia(self._fotografia(semente=20261029))
        self.assertNotEqual(primeiro.checksum_sha256, segundo.checksum_sha256)

    def test_detecta_envelope_adulterado(self) -> None:
        envelope = envelopar_fotografia(self._fotografia())
        adulterado = EnvelopeFotografia(envelope.conteudo_json + " ", envelope.checksum_sha256)
        self.assertFalse(verificar_envelope_fotografia(adulterado))

    def test_rejeita_tipos_ambiguos_e_parametros_incompletos(self) -> None:
        with self.assertRaisesRegex(ErroFotografia, "tipo não permitido"):
            self._fotografia(parametros_filtros={**self.parametros, "SOMA": {"valor": 1.5}})
        with self.assertRaisesRegex(ErroFotografia, "corresponder exatamente"):
            self._fotografia(parametros_filtros={"SOMA": {}})

    def test_rejeita_data_de_fotografia_com_horario(self) -> None:
        with self.assertRaisesRegex(ErroFotografia, "data_fotografia deve ser date"):
            self._fotografia(data_fotografia=datetime(2026, 10, 29, 12, 0))


if __name__ == "__main__":
    unittest.main()
