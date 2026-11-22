import inspect
import unittest

import msen.padroes as padroes
from msen.padroes import (
    CodigoPadraoInvalido,
    DetectorJaRegistrado,
    DetectorNaoRegistrado,
    RegistroDetectores,
)


def detector_falso(dezenas: tuple[int, ...]) -> bool:
    """Detector controlado usado somente pelos testes da infraestrutura."""

    return False


class EstruturaPadroesTestCase(unittest.TestCase):
    def test_pacote_inicia_sem_detector_antecipado(self):
        registro = RegistroDetectores()
        self.assertEqual((), registro.chaves_registradas())

    def test_registra_e_recupera_detector_pela_chave_semantica(self):
        registro = RegistroDetectores()
        registro.registrar("duas_dezenas_sequenciais", detector_falso)
        self.assertTrue(registro.contem("duas_dezenas_sequenciais"))
        self.assertIs(detector_falso, registro.obter("duas_dezenas_sequenciais"))
        self.assertEqual(("duas_dezenas_sequenciais",), registro.chaves_registradas())

    def test_rejeita_chave_fora_do_contrato(self):
        registro = RegistroDetectores()
        for chave in ("1invalida", "ComMaiuscula", "com-hifen", "com espaço", ""):
            with self.subTest(chave=chave):
                with self.assertRaises(CodigoPadraoInvalido):
                    registro.registrar(chave, detector_falso)

    def test_rejeita_objeto_que_nao_seja_funcao_chamavel(self):
        registro = RegistroDetectores()
        with self.assertRaises(TypeError):
            registro.registrar("duas_dezenas_sequenciais", None)  # type: ignore[arg-type]

    def test_nao_substitui_detector_ja_registrado(self):
        registro = RegistroDetectores()
        registro.registrar("duas_dezenas_sequenciais", detector_falso)
        with self.assertRaises(DetectorJaRegistrado):
            registro.registrar("duas_dezenas_sequenciais", lambda dezenas: True)

    def test_diferencia_detector_pendente_de_resultado_falso(self):
        registro = RegistroDetectores()
        with self.assertRaises(DetectorNaoRegistrado):
            registro.obter("duas_dezenas_sequenciais")

        registro.registrar("duas_dezenas_sequenciais", detector_falso)
        self.assertFalse(registro.obter("duas_dezenas_sequenciais")((1, 2, 3, 4, 5, 6)))

    def test_todos_os_elementos_publicos_exportados_possuem_descricao(self):
        for nome in padroes.__all__:
            with self.subTest(nome=nome):
                elemento = getattr(padroes, nome)
                if inspect.isclass(elemento) or inspect.isfunction(elemento):
                    self.assertTrue(inspect.getdoc(elemento))

        for nome in ("registrar", "obter", "contem", "chaves_registradas"):
            with self.subTest(nome=f"RegistroDetectores.{nome}"):
                self.assertTrue(inspect.getdoc(getattr(RegistroDetectores, nome)))


if __name__ == "__main__":
    unittest.main()
