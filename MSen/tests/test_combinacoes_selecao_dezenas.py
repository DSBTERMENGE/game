from io import StringIO
import unittest

from msen.services import (
    ErroCombinacoesSelecao,
    calcular_previa_combinacoes,
    exportar_combinacoes_csv,
    gerar_combinacoes_seis_dezenas,
    validar_combinacoes_alvo_ativo,
)


class _CursorAlvo:
    def __init__(self, ativo=True, encerrado=False, dezenas=range(1, 8)):
        self.ativo = ativo
        self.encerrado = encerrado
        self.dezenas = tuple(dezenas)
        self.consulta = ""

    def __enter__(self): return self
    def __exit__(self, *_): return False
    def execute(self, consulta, _parametros): self.consulta = consulta
    def fetchone(self):
        return (self.ativo, self.encerrado) if "registro_ativo" in self.consulta else None
    def fetchall(self): return tuple((dezena,) for dezena in self.dezenas)


class _ConexaoAlvo:
    def __init__(self, ativo=True, encerrado=False, dezenas=range(1, 8)):
        self.ativo = ativo
        self.encerrado = encerrado
        self.dezenas = dezenas

    def cursor(self): return _CursorAlvo(self.ativo, self.encerrado, self.dezenas)


class CombinacoesSelecaoDezenasTest(unittest.TestCase):
    def test_exige_origem_ativa_e_dezenas_correspondentes(self) -> None:
        jogo = ((1, 2, 3, 4, 5, 6),)
        self.assertEqual(
            set(range(1, 8)),
            validar_combinacoes_alvo_ativo(_ConexaoAlvo(), 9, jogo),
        )
        with self.assertRaises(ErroCombinacoesSelecao) as inativa:
            validar_combinacoes_alvo_ativo(_ConexaoAlvo(ativo=False), 9, jogo)
        self.assertEqual("SELECAO_NAO_ATIVA", inativa.exception.codigo)
        with self.assertRaises(ErroCombinacoesSelecao) as encerrada:
            validar_combinacoes_alvo_ativo(
                _ConexaoAlvo(encerrado=True), 9, jogo
            )
        self.assertEqual("SELECAO_ENCERRADA", encerrada.exception.codigo)
        self.assertEqual(
            set(range(1, 8)),
            validar_combinacoes_alvo_ativo(
                _ConexaoAlvo(encerrado=True), 9, jogo,
                permitir_encerrado=True,
            ),
        )
        with self.assertRaises(ErroCombinacoesSelecao) as divergente:
            validar_combinacoes_alvo_ativo(
                _ConexaoAlvo(dezenas=range(1, 6)), 9, jogo
            )
        self.assertEqual("COMBINACAO_FORA_DO_ALVO", divergente.exception.codigo)

    def test_calcula_c_n_6_sem_materializar(self) -> None:
        previa = calcular_previa_combinacoes(range(1, 61))
        self.assertEqual(previa.quantidade_combinacoes, 50_063_860)
        self.assertTrue(previa.volume_elevado)
        self.assertTrue(previa.exige_confirmacao)

    def test_gera_sem_repeticao_em_ordem_deterministica(self) -> None:
        jogos = tuple(gerar_combinacoes_seis_dezenas((8, 1, 7, 2, 6, 3, 5)))
        self.assertEqual(len(jogos), 7)
        self.assertEqual(jogos[0], (1, 2, 3, 5, 6, 7))
        self.assertEqual(jogos[-1], (2, 3, 5, 6, 7, 8))
        self.assertEqual(len(jogos), len(set(jogos)))

    def test_rejeita_dezenas_repetidas(self) -> None:
        with self.assertRaisesRegex(ValueError, "não podem se repetir"):
            calcular_previa_combinacoes((1, 2, 3, 4, 5, 5))

    def test_exportacao_exige_autorizacao(self) -> None:
        with self.assertRaises(ErroCombinacoesSelecao) as contexto:
            exportar_combinacoes_csv(range(1, 7), StringIO())
        self.assertEqual(contexto.exception.codigo, "OPERACAO_NAO_AUTORIZADA")

    def test_exporta_csv_autorizado(self) -> None:
        destino = StringIO()
        total = exportar_combinacoes_csv(
            range(1, 8), destino, autorizar_exportacao=True
        )
        self.assertEqual(total, 7)
        linhas = destino.getvalue().splitlines()
        self.assertEqual(len(linhas), 8)
        self.assertEqual(linhas[1], "1,1,2,3,4,5,6")

    def test_volume_elevado_exige_confirmacao_adicional(self) -> None:
        with self.assertRaises(ErroCombinacoesSelecao) as contexto:
            exportar_combinacoes_csv(
                range(1, 21), StringIO(), autorizar_exportacao=True
            )
        self.assertEqual(
            contexto.exception.codigo, "VOLUME_ELEVADO_NAO_CONFIRMADO"
        )


if __name__ == "__main__":
    unittest.main()
