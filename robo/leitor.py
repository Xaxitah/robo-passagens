"""Leitor de preços da SerpApi (Google Voos).

Adaptado de providers/serp.py do FareBot, licença MIT; ver LICENCAS.md.
A chave vai no endereço da requisição: nenhum erro daqui pode mostrar o endereço.
"""
import json
import urllib.parse
import urllib.request
from dataclasses import dataclass

from . import config

URL = "https://serpapi.com/"


class ErroBusca(Exception):
    """A leitura falhou. A mensagem nunca traz a chave nem o endereço."""


@dataclass(frozen=True)
class Voo:
    aeroporto: str
    ida: str
    volta: str
    preco: int
    saida: str
    chegada: str
    duracao_min: int
    escalas: tuple
    companhias: tuple
    troca_aeroporto: tuple  # pares (chega em, sai de)


def _pedir(caminho: str, parametros: dict, chave: str) -> dict:
    url = URL + caminho + "?" + urllib.parse.urlencode({**parametros, "api_key": chave})
    try:
        with urllib.request.urlopen(url, timeout=60) as r:
            dados = json.loads(r.read())
    except Exception as e:
        raise ErroBusca(f"sem resposta do serviço de preços ({type(e).__name__})") from None
    if not isinstance(dados, dict):
        raise ErroBusca("resposta inesperada do serviço de preços")
    return dados


def interpretar(resposta: dict, ida: str, volta: str) -> list:
    voos = []
    for item in (resposta.get("best_flights") or []) + (resposta.get("other_flights") or []):
        trechos, preco = item.get("flights") or [], item.get("price")
        if not trechos or not isinstance(preco, (int, float)) or preco <= 0:
            continue
        try:
            destino = trechos[-1]["arrival_airport"]["id"]
            if destino not in config.AEROPORTOS:
                continue
            voos.append(Voo(
                aeroporto=destino, ida=ida, volta=volta, preco=round(preco),
                saida=trechos[0]["departure_airport"]["time"],
                chegada=trechos[-1]["arrival_airport"]["time"],
                duracao_min=int(item.get("total_duration") or 0),
                escalas=tuple(e["id"] for e in item.get("layovers") or []),
                companhias=tuple(dict.fromkeys(t["airline"] for t in trechos)),
                troca_aeroporto=tuple((a["arrival_airport"]["id"], b["departure_airport"]["id"])
                                      for a, b in zip(trechos, trechos[1:])
                                      if a["arrival_airport"]["id"] != b["departure_airport"]["id"]),
            ))
        except (KeyError, TypeError):
            continue
    return sorted(voos, key=lambda v: v.preco)


def buscar(chave: str, ida: str, volta: str) -> tuple:
    """Uma busca paga: os 4 aeroportos, 2 adultos. Devolve (voos, link do Google)."""
    resposta = _pedir("search.json", {
        "engine": "google_flights", "type": 1, "departure_id": config.ORIGEM,
        "arrival_id": ",".join(config.AEROPORTOS), "outbound_date": ida, "return_date": volta,
        "adults": config.ADULTOS, "travel_class": 1, "stops": 3,
        "max_duration": config.DURACAO_MAXIMA_MIN, "sort_by": 2,
        "currency": "BRL", "hl": "pt-br", "gl": "br",
    }, chave)
    erro = resposta.get("error")
    if erro and "returned any results" not in str(erro):
        raise ErroBusca("o serviço de preços recusou a busca")
    try:
        link = (resposta.get("search_metadata") or {}).get("google_flights_url") or ""
        return interpretar(resposta, ida, volta), link
    except Exception as e:
        raise ErroBusca(f"não entendi a resposta do serviço de preços ({type(e).__name__})") from None


def saldo(chave: str) -> int:
    """Buscas que restam no mês. Não gasta busca."""
    valor = _pedir("account.json", {}, chave).get("total_searches_left")
    if not isinstance(valor, int):
        raise ErroBusca("não consegui ver o saldo de buscas")
    return valor
