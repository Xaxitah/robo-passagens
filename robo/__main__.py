"""Roda o robô uma vez. Ele mesmo decide o que está devido neste momento."""
import os
import sys
from dataclasses import asdict
from datetime import datetime
from pathlib import Path

from . import config, leitor as leitor_real, regras
from .agenda import horario_devido, pares_do, resumo_devido
from .historico import carregar, escrever, gravar
from .leitor import ErroBusca
from .telegram import Telegram

FILA_MAXIMA = 10
NAO_VI = "não consegui ver"
SEM_SALDO = "acabaram as buscas grátis do mês"


def _mais_baratos(voos: list) -> list:
    """O mais barato de cada aeroporto (os voos já chegam em ordem de preço)."""
    escolhidos = {}
    for v in voos:
        escolhidos.setdefault(v.aeroporto, v)
    return [{k: c for k, c in asdict(v).items() if k not in ("ida", "volta")} for v in escolhidos.values()]


def _ler(agora: datetime, horario: int, leitor, chave: str) -> dict:
    todos = pares_do(horario, len(config.COMPLETA))
    try:
        permitidos, motivo = pares_do(horario, leitor.saldo(chave)), SEM_SALDO
    except ErroBusca:
        permitidos, motivo = [], NAO_VI
    pares = []
    for ida, volta in todos:
        par = {"ida": ida, "volta": volta}
        if (ida, volta) not in permitidos:
            pares.append({**par, "erro": motivo})
            continue
        try:
            voos, link = leitor.buscar(chave, ida, volta)
            pares.append({**par, "link": link, "voos": _mais_baratos(voos)})
        except ErroBusca:
            pares.append({**par, "erro": NAO_VI})
    return {"quando": agora.isoformat(timespec="seconds"), "horario": horario, "pares": pares}


def rodar(agora: datetime, pasta: Path, leitor, telegram, chave: str) -> None:
    leituras, estado = carregar(pasta)

    def enviar(texto):
        if estado["fila"] or not telegram.enviar(texto):
            estado["fila"] = (estado["fila"] + [texto])[-FILA_MAXIMA:]

    comandos, estado["ultimo_comando"] = telegram.comandos(estado["ultimo_comando"])
    ordens = [c for c in comandos if c in ("/parar", "/ligar")]
    if ordens and (ordens[-1] == "/parar") != estado["parado"]:
        estado["parado"] = not estado["parado"]
        if estado["parado"]:
            estado["fila"] = []
        enviar("⏸️ Pronto, parei. Não faço mais leituras nem mando mensagens. Para voltar, mande /ligar."
               if estado["parado"] else "▶️ Pronto, voltei a vigiar as passagens.")
    if estado["parado"]:
        while estado["fila"] and telegram.enviar(estado["fila"][0]):
            estado["fila"].pop(0)
        gravar(pasta, leituras, estado)
        print("parado a pedido")
        return

    while estado["fila"] and telegram.enviar(estado["fila"][0]):
        estado["fila"].pop(0)

    horario = horario_devido(agora, leituras)
    if horario is not None:
        leitura = _ler(agora, horario, leitor, chave)
        leituras.append(leitura)
        achado, preco = regras.boa_opcao(leitura, estado["menor"]), regras.menor_da(leitura)
        primeira = estado["menor"] is None and preco is not None
        if achado:
            leitura["alerta"] = True
        if preco is not None:
            estado["menor"] = min(preco, estado["menor"] or preco)
        gravar(pasta, leituras, estado)
        if primeira:
            enviar(regras.texto_inicio(preco))
        if achado:
            enviar(regras.texto_alerta(achado["par"], achado["voo"], leitura["quando"]))
        print(f"leitura das {horario}h: {sum('voos' in p for p in leitura['pares'])} de {len(leitura['pares'])} buscas")

    if resumo_devido(agora, estado) and leituras:
        enviar(regras.texto_resumo(leituras, agora))
        estado["resumo_em"] = agora.date().isoformat()
        print("resumo feito")

    if regras.teste_devido(leituras, agora, estado):
        texto = regras.texto_teste(leituras)
        escrever(pasta / "teste.json", {"texto": texto})
        enviar("🌙 " + texto)
        estado["teste_enviado"] = True

    gravar(pasta, leituras, estado)


def main() -> None:
    nomes = ("SERPAPI_KEY", "TELEGRAM_TOKEN", "TELEGRAM_CONVERSA")
    faltam = [n for n in nomes if not os.environ.get(n, "").strip()]
    if faltam:
        sys.exit("Falta guardar no cofre do GitHub: " + ", ".join(faltam))
    chave, token, conversa = (os.environ[n].strip() for n in nomes)
    rodar(datetime.now(config.FUSO), Path(__file__).resolve().parent.parent / "dados",
          leitor_real, Telegram(token, conversa), chave)


if __name__ == "__main__":
    main()
