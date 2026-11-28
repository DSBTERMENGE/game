from pathlib import Path
import unittest


RAIZ = Path(__file__).resolve().parents[2]


class FrontendIntegracaoCefTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = (RAIZ / "frontend/integracao-cef.html").read_text(encoding="utf-8")
        cls.js = (RAIZ / "frontend/js/integracao-cef.js").read_text(encoding="utf-8")

    def test_pagina_expoe_registro_unico_sem_crud_de_versoes(self):
        self.assertIn('id="form-parametros-cef"', self.html)
        self.assertIn("Parâmetros atuais", self.html)
        self.assertNotIn(">Nova<", self.html)
        self.assertNotIn(">Excluir<", self.html)

    def test_consulta_e_atualiza_endpoint_atual(self):
        self.assertIn('fetch("/api/integracao-cef/parametros")', self.js)
        self.assertIn('method: "PUT"', self.js)
        self.assertNotIn("/configuracoes", self.js)

    def test_preco_de_seis_esta_representado_sem_modo_real_antigo(self):
        self.assertNotIn('id="cef-modo-real"', self.html)
        self.assertIn('id="cef-preco-seis"', self.html)
        self.assertIn("quantidade_dezenas: 6", self.js)
        self.assertNotIn('id="cef-precos"', self.html)

    def test_custo_concurso_usa_lote_registrado_sem_quantidade_manual(self):
        self.assertIn("Custo do concurso", self.html)
        self.assertNotIn('id="form-estudo-custo-cef"', self.html)
        self.assertNotIn('id="cef-quantidade-combinacoes"', self.html)
        self.assertNotIn("cobertura equivalente", self.html)
        self.assertIn("/custo", self.js)
        self.assertIn('e["cef-lote-jogos"].value', self.js)

    def test_envio_exibe_lote_registrado_botao_e_pre_validacao(self):
        self.assertIn('id="cef-lote-jogos"', self.html)
        self.assertIn("Envio de apostas", self.html)
        self.assertIn('id="botao-enviar-apostas-cef"', self.html)
        self.assertIn("/api/integracao-cef/lotes-elegiveis", self.js)
        self.assertIn("/envio/validacao", self.js)

    def test_menu_principal_aponta_para_a_pagina(self):
        paginas = tuple((RAIZ / "frontend").glob("*.html"))
        sem_link = [pagina.name for pagina in paginas if pagina.name != "graficos-frequencias.html" and
                    "/integracao-cef.html" not in pagina.read_text(encoding="utf-8")]
        self.assertEqual([], sem_link)

    def test_conferencia_oferece_filtros_detalhamento_e_pdf(self):
        self.assertIn('id="botao-conferir-cef"', self.html)
        self.assertIn('value="todos"', self.html)
        self.assertIn('value="maior_3"', self.html)
        self.assertIn('id="botao-pdf-cef"', self.html)
        self.assertIn("/relatorio?filtro=", self.js)
        self.assertIn("/relatorio.pdf?filtro=", self.js)
        self.assertIn("identificacao_externa", self.js)

    def test_blocos_antigos_foram_removidos(self):
        self.assertNotIn("Remessas simuladas e fotografias reais", self.html)
        self.assertNotIn('id="titulo-modo-real-cef"', self.html)
        self.assertNotIn('id="modal-fotografia-real-cef"', self.html)
        self.assertNotIn('id="modal-execucao-real-cef"', self.html)

    def test_falhas_da_pre_validacao_sao_exibidas_em_modal(self):
        self.assertEqual(1, self.html.count('id="modal-validacao-envio-cef"'))
        self.assertIn('id="itens-validacao-envio-cef"', self.html)
        self.assertIn("abrirResultadoValidacao", self.js)
        self.assertIn("Não foi possível iniciar o envio", self.js)

    def test_confirmacao_resume_grupos_quantidade_e_custo(self):
        self.assertEqual(1, self.html.count('id="modal-confirmacao-envio-cef"'))
        self.assertIn('id="confirmacao-grupos-completos-cef"', self.html)
        self.assertIn('id="confirmacao-grupo-parcial-cef"', self.html)
        self.assertIn('id="confirmacao-total-apostas-cef"', self.html)
        self.assertIn('id="confirmacao-custo-cef"', self.html)
        self.assertIn('id="confirmar-envio-apostas-cef"', self.html)
        self.assertIn("abrirConfirmacaoEnvio(validacao)", self.js)
        self.assertIn("resumo.quantidade_envios_completos", self.js)
        self.assertIn("resumo.combinacoes_avulsas", self.js)

    def test_processamento_sequencial_exibe_progresso(self):
        self.assertEqual(1, self.html.count('id="modal-progresso-envio-cef"'))
        self.assertIn('id="barra-progresso-envio-cef"', self.html)
        self.assertIn("CONFIRMAR_ENVIO_APOSTAS", self.js)
        self.assertIn("/envio/execucoes", self.js)
        self.assertIn("acompanharEnvioApostas", self.js)
        self.assertIn("AGUARDANDO_CONFIRMACAO_CEF", self.js)

    def test_confirmacao_real_exige_comprovante_pdf(self):
        self.assertIn('id="arquivo-comprovante-cef"', self.html)
        self.assertIn('id="importar-comprovante-cef"', self.html)
        self.assertIn("/comprovante", self.js)
        self.assertIn("importarComprovanteCef", self.js)


if __name__ == "__main__":
    unittest.main()
