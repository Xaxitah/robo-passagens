"""Monta cópias do painel com dados de exemplo: python -m testes.gerar_exemplos <pasta>"""
import json
import shutil
import sys
from datetime import datetime, timedelta
from pathlib import Path

from robo import config

RAIZ = Path(__file__).resolve().parent.parent
GOOGLE = "https://www.google.com/travel/flights"
BASE = {"FRA": (16012, "05:05", "12:30", 1525, ["BSB", "LIS"], ["LATAM", "TAP"]),
        "BER": (17031, "05:05", "13:10", 1565, ["BSB", "LIS"], ["LATAM", "TAP"]),
        "HAM": (17095, "10:30", "15:55", 1405, ["GRU", "LIS"], ["LATAM", "TAP"]),
        "HAJ": (17107, "10:10", "17:20", 1510, ["GRU", "FRA"], ["GOL", "Lufthansa"])}


def leitura(quando, horario, soma=0, aeroportos=BASE, voo=None):
    pares = config.COMPLETA if horario == 5 else [config.SENTINELA]
    dia_seguinte = {"2027-07-14": "2027-07-15", "2027-07-13": "2027-07-14"}
    return {"quando": quando.isoformat(timespec="seconds"), "horario": horario, "pares": [
        {"ida": i, "volta": v, "link": GOOGLE, "voos": [
            {"aeroporto": a, "preco": BASE[a][0] + soma + n * 230, "saida": f"{i} {BASE[a][1]}",
             "chegada": f"{dia_seguinte[i]} {BASE[a][2]}", "duracao_min": BASE[a][3], "escalas": BASE[a][4],
             "companhias": BASE[a][5], "troca_aeroporto": [["CGH", "GRU"]] if a == "HAM" and n == 1 else [], **(voo or {})} for a in aeroportos]}
        for n, (i, v) in enumerate(pares)]}


def serie(dias, fim, **extra):
    saida = []
    for d in range(dias, -1, -1):
        for h in config.HORARIOS:
            q = (fim - timedelta(days=d)).replace(hour=h, minute=7, second=0, microsecond=0)
            if q <= fim:
                saida.append(leitura(q, h, ((d * 7 + h * 3) % 11) * 170 - 300, **extra))
    return saida


def casos(agora):
    erro = lambda q, h: {"quando": q.isoformat(), "horario": h, "pares": [{"ida": i, "volta": v, "erro": "não consegui ver"} for i, v in config.COMPLETA]}
    extremo = serie(60, agora)
    extremo[-1] = leitura(agora, extremo[-1]["horario"], 0, ["FRA", "HAM"], {
        "preco": 123456, "troca_aeroporto": [["CGH", "GRU"]], "escalas": ["CGH", "XYZ"], "chegada": "2027-07-16 00:05",
        "companhias": ["Azul Linhas Aéreas Brasileiras", "Lufthansa CityLine operado por Air Dolomiti", "TAP Air Portugal"]})
    extremo[-1]["pares"].append({"ida": "2027-07-13", "volta": "2027-07-28", "erro": "não consegui ver"})
    return {"exemplo": serie(8, agora), "vazio": [], "extremo": extremo,
            "erro": serie(1, agora - timedelta(days=2)) + [erro(agora - timedelta(days=2) + timedelta(minutes=1), 5)],
            "um": [leitura(agora, 2, 0, ["FRA"])]}


def main():
    destino = Path(sys.argv[1])
    for nome, leituras in casos(datetime.now(config.FUSO)).items():
        pasta = destino / nome
        shutil.copytree(RAIZ / "painel", pasta, dirs_exist_ok=True)
        (pasta / "dados").mkdir(exist_ok=True)
        (pasta / "dados/historico.json").write_text(json.dumps(leituras, ensure_ascii=False), encoding="utf-8")
        if nome == "extremo":
            (pasta / "dados/teste.json").write_text(json.dumps({"texto": "Teste da madrugada, depois de 28 dias: a madrugada de terça e quarta ficou 3% mais barata. Preço típico: R$ 15.900, contra R$ 16.400 nos outros horários. É um indício, não uma certeza."}, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
