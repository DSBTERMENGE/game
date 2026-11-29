from datetime import date
import unittest

from msen.modelos import ResultadoEntrada
from msen.services.cliente_resultados_caixa import (
    ConcursoCaixa,
    ErroConsultaResultadosCaixa,
)
from msen.services.diagnostico_resultados_caixa import (
    ATUALIZADO,
    CAIXA_INDISPONIVEL,
    DESATUALIZADO,
    DIVERGENTE,
    comparar_ultimo_resultado,
    diagnosticar_atualizacao_resultados,
)


def resultado(numero=3091, data="26/11/2026", dezenas=None):
    return ResultadoEntrada.criar(
        data_resultado=data,
        numero_ap=numero,
        resultados=dezenas or [4, 19, 22, 23, 28, 37],
    )


def oficial(numero=3091, data="26/11/2026", dezenas=None):
    return ConcursoCaixa(
        resultado=resultado(numero, data, dezenas),
        ultimo_concurso=True,
        numero_concurso_anterior=numero - 1,
        numero_proximo_concurso=numero + 1,
        data_proximo_concurso=date(2026, 11, 29),
        indicador_concurso_especial=1,
    )


class ComparacaoUltimoResultadoTest(unittest.TestCase):
    def test_identifica_banco_atualizado(self):
        item = comparar_ultimo_resultado(resultado(), oficial())
        self.assertEqual(ATUALIZADO, item.estado)
        self.assertTrue(item.atualizado)
        self.assertEqual(3092, item.proximo_concurso_caixa)
        self.assertEqual(0, item.quantidade_pendente)

    def test_identifica_intervalo_pendente(self):
        item = comparar_ultimo_resultado(
            resultado(3051, "01/08/2026"), oficial(3091)
        )
        self.assertEqual(DESATUALIZADO, item.estado)
        self.assertEqual(3052, item.primeiro_concurso_pendente)
        self.assertEqual(3091, item.ultimo_concurso_pendente)
        self.assertEqual(40, item.quantidade_pendente)

    def test_banco_vazio_precisa_do_historico_completo(self):
        item = comparar_ultimo_resultado(None, oficial(3091))
        self.assertEqual(DESATUALIZADO, item.estado)
        self.assertEqual(1, item.primeiro_concurso_pendente)
        self.assertEqual(3091, item.quantidade_pendente)

    def test_numero_local_posterior_e_divergente(self):
        item = comparar_ultimo_resultado(resultado(3092), oficial(3091))
        self.assertEqual(DIVERGENTE, item.estado)

    def test_mesmo_numero_com_data_diferente_e_divergente(self):
        item = comparar_ultimo_resultado(
            resultado(3091, "25/11/2026"), oficial(3091)
        )
        self.assertEqual(DIVERGENTE, item.estado)

    def test_mesmo_numero_com_dezenas_diferentes_e_divergente(self):
        item = comparar_ultimo_resultado(
            resultado(3091, dezenas=[1, 2, 3, 4, 5, 6]), oficial(3091)
        )
        self.assertEqual(DIVERGENTE, item.estado)


class _Cursor:
    def __init__(self, linha):
        self.linha = linha

    def __enter__(self): return self
    def __exit__(self, *_args): return None
    def execute(self, _sql): return None
    def fetchone(self): return self.linha


class _Transacao:
    def __enter__(self): return self
    def __exit__(self, *_args): return None


class _Conexao:
    def __init__(self, linha): self.linha = linha
    def transaction(self): return _Transacao()
    def cursor(self): return _Cursor(self.linha)


class _Fonte:
    def __init__(self, item=None, erro=None):
        self.item = item
        self.erro = erro

    def obter_ultimo_concurso(self):
        if self.erro:
            raise self.erro
        return self.item


class DiagnosticoAtualizacaoTest(unittest.TestCase):
    def test_consulta_banco_e_fonte_sem_gravar(self):
        linha = (date(2026, 11, 26), 3091, 4, 19, 22, 23, 28, 37)
        item = diagnosticar_atualizacao_resultados(_Conexao(linha), _Fonte(oficial()))
        self.assertEqual(ATUALIZADO, item.estado)

    def test_falha_da_fonte_retorna_estado_indisponivel(self):
        linha = (date(2026, 11, 26), 3091, 4, 19, 22, 23, 28, 37)
        erro = ErroConsultaResultadosCaixa("CAIXA_INDISPONIVEL", "falhou")
        item = diagnosticar_atualizacao_resultados(_Conexao(linha), _Fonte(erro=erro))
        self.assertEqual(CAIXA_INDISPONIVEL, item.estado)
        self.assertEqual(3091, item.ultimo_local.numero_ap)


if __name__ == "__main__":
    unittest.main()
