"""Roda o robô uma vez. Ele mesmo decide o que está devido neste momento."""
import os
import sys
import time
from dataclasses import asdict
from datetime import datetime
from pathlib import Path

from . import config, leitor as leitor_real, regras
from .agenda import horario_devido, pares_do, resumo_devido
from .historico import carregar, escrever, gravar
from .leitor import ErroBusca
from .telegram import Telegram

FILA_MAXIMA = 10


def _mais_baratos(voos: list) -> list:
    """O mais barato de cada aeroporto (os voos já chegam em ordem de preço)."""
    escolhidos = {}
    for v in voos:
        escolhidos.setdefault(v.aeroporto, v)
    return [{k: c for k, c in asdict(v).items() if k not in ("ida", "volta")} for v in escolhidos.values()]


def _saldo(leitor, chave: str, espera: int):
    """O saldo é grátis de consultar: tenta 3 vezes antes de desistir."""
    for tentativa in range(3):
        try:
            return leitor.saldo(chave)
        except ErroBusca as e:
            print(f"saldo: {e}")
            if tentativa < 2:
                time.sleep(espera)
    return None


def _ler(agora: datetime, horario: int, saldo, leitor, chave: str) -> dict:
    permitidos = pares_do(horario, saldo or 0)
    pares = []
    for ida, volta in pares_do(horario, len(config.COMPLETA)):
        par = {"ida": ida, "volta": volta}
        if (ida, volta) not in permitidos:
            pares.append({**par, "erro": config.NAO_VI if saldo is None else config.SEM_SALDO})
            continue
        try:
            voos, link = leitor.buscar(chave, ida, volta)
            pares.append({**par, "link": link, "voos": _mais_baratos(voos)})
        except ErroBusca as e:
            print(f"busca: {e}")
            pares.append({**par, "erro": config.NAO_VI})
    return {"quando": agora.isoformat(timespec="seconds"), "horario": horario, "pares": pares}


def rodar(agora: datetime, pasta: Path, leitor, telegram, chave: str, espera: int = 10) -> bool:
    """Devolve False quando algo precisa da atenção de quem cuida do robô."""
    leituras, estado = carregar(pasta)
    estado["mes"] = f"{agora:%Y-%m}"  # muda o arquivo uma vez por mês: o GitHub desliga robô parado há 60 dias
    recebidos = []
    certo = True

    def avisar(texto):
        fila = estado["fila"] + [texto]
        while len(fila) > FILA_MAXIMA:  # resumo velho não faz falta; alerta faz
            fila.pop(next((i for i, m in enumerate(fila) if m.startswith("☀️")), 0))
        estado["fila"] = fila

    def despachar():
        """Grava antes de enviar: se algo cair no meio, o aviso repete, mas não se perde."""
        gravar(pasta, leituras, estado)
        if recebidos:
            telegram.confirmar(list(recebidos))
            recebidos.clear()
        while estado["fila"] and telegram.enviar(estado["fila"][0]):
            estado["fila"].pop(0)
        gravar(pasta, leituras, estado)

    comandos, numeros = telegram.comandos(estado["recados_lidos"])
    if numeros:
        recebidos.extend(numeros)
        estado["recados_lidos"] = numeros
    ordens = [c for c in comandos if c in ("/parar", "/ligar")]
    if ordens:
        parar = ordens[-1] == "/parar"
        if parar:
            estado["fila"] = []
        elif estado["parado"]:
            estado["ligado_desde"] = agora.replace(minute=0, second=0, microsecond=0,
                                                   hour=max(h for h in config.HORARIOS if h <= agora.hour)).isoformat()
        estado["parado"] = parar
        avisar("⏸️ Pronto, parei. Não faço mais leituras nem mando mensagens. Para voltar, mande /ligar."
               if parar else "▶️ Pronto, voltei a vigiar as passagens.")
    despachar()
    if estado["parado"]:
        print("parado a pedido")
        return not estado["fila"]

    horario = horario_devido(agora, leituras)
    if horario is not None:
        saldo = _saldo(leitor, chave, espera)
        vez = f"{agora.date()} {horario}h"
        if saldo is None and estado["saldo_falhou"] != vez:
            estado["saldo_falhou"] = vez  # nada foi cobrado: deixa a segunda chance tentar
            print(f"leitura das {horario}h adiada")
        else:
            leitura = _ler(agora, horario, saldo, leitor, chave)
            leituras.append(leitura)
            certo = regras.leu_algo(leitura)
            achado, preco = regras.boa_opcao(leitura, estado["menor"]), regras.menor_da(leitura)
            if estado["menor"] is None and preco is not None:
                avisar(regras.texto_inicio(leitura))
            if achado:
                leitura["alerta"] = True
                avisar(regras.texto_alerta(achado["par"], achado["voo"], leitura["quando"]))
            if preco is not None:
                estado["menor"] = min(preco, estado["menor"] or preco)
            despachar()
            print(f"leitura das {horario}h: {sum('voos' in p for p in leitura['pares'])} de {len(leitura['pares'])} buscas")

    if resumo_devido(agora, estado) and leituras:
        avisar(regras.texto_resumo(leituras, agora, estado["ligado_desde"]))
        estado["resumo_em"] = agora.date().isoformat()
        print("resumo feito")

    if regras.teste_devido(leituras, agora, estado):
        texto = regras.texto_teste(leituras)
        escrever(pasta / "teste.json", {"texto": texto})
        avisar("🌙 " + texto)
        estado["teste_enviado"] = True

    despachar()
    return certo and not estado["fila"]


def main() -> None:
    nomes = ("SERPAPI_KEY", "TELEGRAM_TOKEN", "TELEGRAM_CONVERSA")
    faltam = [n for n in nomes if not os.environ.get(n, "").strip()]
    if faltam:
        sys.exit("Falta guardar no cofre do GitHub: " + ", ".join(faltam))
    chave, token, conversa = (os.environ[n].strip() for n in nomes)
    certo = rodar(datetime.now(config.FUSO), Path(__file__).resolve().parent.parent / "dados",
                  leitor_real, Telegram(token, conversa), chave)
    if not certo:
        sys.exit("Algo precisa de atenção: veja as linhas acima. Os dados foram guardados.")


if __name__ == "__main__":
    main()
