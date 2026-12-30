"""Tudo o que se ajusta no robô fica aqui."""
from zoneinfo import ZoneInfo

FUSO = ZoneInfo("America/Campo_Grande")
ORIGEM = "CGR"
AEROPORTOS = {"FRA": "Frankfurt", "HAJ": "Hannover", "HAM": "Hamburgo", "BER": "Berlim"}
# Só os que dividem a mesma cidade, para explicar a troca de aeroporto. Os outros aparecem pela sigla.
APELIDOS = {"CGH": "Congonhas", "GRU": "Guarulhos", "VCP": "Viracopos", "GIG": "Galeão", "SDU": "Santos Dumont"}
ADULTOS = 2
DURACAO_MAXIMA_MIN = 1560
LIMITE = 17000
SENTINELA = ("2027-07-14", "2027-07-28")
COMPLETA = [
    SENTINELA,
    ("2027-07-14", "2027-07-27"),
    ("2027-07-14", "2027-07-29"),
    ("2027-07-13", "2027-07-28"),
]
HORARIOS = (0, 2, 5, 12, 18)
HORARIO_COMPLETO = 5
HORA_RESUMO = 6
FIM_RESUMO = 12
DIAS_TESTE = 28

PAINEL = "https://xaxitah.github.io/robo-passagens/"
OUTROS_SITES = {
    "Skyscanner": "https://www.skyscanner.com.br/transporte/passagens-aereas/{de_min}/{para_min}/{ida_curta}/{volta_curta}/?adultsv2=2&cabinclass=economy",
    "Decolar": "https://www.decolar.com/shop/flights/results/roundtrip/{de}/{para}/{ida}/{volta}/2/0/0",
    "Kayak": "https://www.kayak.com.br/flights/{de}-{para}/{ida}/{volta}/2adults",
}

NAO_VI = "não consegui ver"
SEM_SALDO = "acabaram as buscas grátis do mês"
