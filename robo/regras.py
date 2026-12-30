"""O que é boa opção e o que se diz ao viajante."""
from . import config


def _mais_barato(leitura: dict):
    achados = [(v["preco"], par, v) for par in leitura["pares"] for v in par.get("voos", [])]
    return min(achados, key=lambda a: a[0]) if achados else None


def menor_da(leitura: dict):
    achado = _mais_barato(leitura)
    return achado[0] if achado else None


def boa_opcao(leitura: dict, menor):
    """Até o limite E mais barato que tudo já visto. A primeira leitura (menor=None) só vira ponto de partida."""
    achado = _mais_barato(leitura)
    if menor is None or not achado or achado[0] > config.LIMITE or achado[0] >= menor:
        return None
    return {"par": achado[1], "voo": achado[2]}
