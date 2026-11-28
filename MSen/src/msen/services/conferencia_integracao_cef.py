"""Regras puras da conferência das combinações da Integração CEF."""


class ErroConferenciaIntegracaoCef(ValueError):
    def __init__(self, codigo: str, mensagem: str):
        super().__init__(mensagem)
        self.codigo = codigo


def calcular_acertos(dezenas, resultado) -> int:
    """Conta a interseção sem depender da ordem das dezenas."""
    conjunto = {int(dezena) for dezena in dezenas}
    sorteadas = {int(dezena) for dezena in resultado}
    if len(sorteadas) != 6 or any(dezena < 1 or dezena > 60 for dezena in sorteadas):
        raise ErroConferenciaIntegracaoCef(
            "RESULTADO_INVALIDO", "O resultado oficial deve possuir seis dezenas distintas."
        )
    return len(conjunto & sorteadas)

