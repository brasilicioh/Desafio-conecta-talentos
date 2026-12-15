"""Clientes HTTP usados para demonstrar a viabilidade das integrações."""


class ErroIntegracao(RuntimeError):
    """Falha explícita na comunicação ou na resposta de uma integração."""
