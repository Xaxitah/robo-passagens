from datetime import datetime, timedelta

from robo import config

HOJE = "2027-01-05"  # uma terça-feira


def h(hora, dia=HOJE):
    return datetime.fromisoformat(f"{dia}T{hora}:00").replace(tzinfo=config.FUSO)


def voo(preco, aeroporto="FRA", **extra):
    return {"aeroporto": aeroporto, "preco": preco, "saida": "2027-07-14 05:05", "chegada": "2027-07-15 12:30",
            "duracao_min": 1525, "escalas": ["BSB", "LIS"], "companhias": ["LATAM"], "troca_aeroporto": False, **extra}


def par(preco, ida="2027-07-14", volta="2027-07-28", **extra):
    return {"ida": ida, "volta": volta, "link": "https://google/x", "voos": [voo(preco, **extra)]}


def leitura(preco, quando=None, horario=0):
    quando = quando or h("00:07")
    return {"quando": quando.isoformat(), "horario": horario, "pares": [par(preco)]}


def leitura_com_erro(quando=None, horario=0):
    quando = quando or h("00:07")
    return {"quando": quando.isoformat(), "horario": horario,
            "pares": [{"ida": "2027-07-14", "volta": "2027-07-28", "erro": "não consegui ver"}]}


def lida(horario, dia="hoje"):
    d = h(f"{horario:02d}:07") - timedelta(days=dia == "ontem")
    return leitura(16000, d, horario)
