"""Decide o que está devido agora. O GitHub pode atrasar, repetir ou descartar execuções."""
from datetime import datetime

from . import config


def dia_de(leitura: dict):
    return datetime.fromisoformat(leitura["quando"]).astimezone(config.FUSO).date()


def horario_devido(agora: datetime, leituras: list):
    horario = max(h for h in config.HORARIOS if h <= agora.hour)
    feito = any(l["horario"] == horario and dia_de(l) == agora.date() for l in leituras)
    return None if feito else horario


def resumo_devido(agora: datetime, estado: dict) -> bool:
    return config.HORA_RESUMO <= agora.hour < config.FIM_RESUMO and estado["resumo_em"] != agora.date().isoformat()


def pares_do(horario: int, saldo: int) -> list:
    pares = config.COMPLETA if horario == config.HORARIO_COMPLETO else [config.SENTINELA]
    return pares[:max(saldo, 0)]
