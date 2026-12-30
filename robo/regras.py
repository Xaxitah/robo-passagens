"""O que é boa opção e o que se diz ao viajante."""
from datetime import datetime, timedelta
from html import escape
from statistics import median

from . import config
from .agenda import dia_de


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


def reais(valor) -> str:
    return "R$ " + f"{round(valor):,}".replace(",", ".")


def _dia(data: str) -> str:
    return f"{data[8:10]}/{data[5:7]}"


def _link(nome: str, endereco: str) -> str:
    return f'<a href="{escape(endereco)}">{nome}</a>'


def _outros_sites(par: dict, aeroporto: str) -> list:
    return [_link(nome, molde.format(de=config.ORIGEM, para=aeroporto, de_min=config.ORIGEM.lower(),
                                     para_min=aeroporto.lower(), ida=par["ida"], volta=par["volta"],
                                     ida_curta=par["ida"][2:].replace("-", ""),
                                     volta_curta=par["volta"][2:].replace("-", "")))
            for nome, molde in config.OUTROS_SITES.items()]


def _onde(par: dict, voo: dict) -> list:
    """Para onde é o preço, em que datas e com quem."""
    return [f"Campo Grande → {config.AEROPORTOS[voo['aeroporto']]}",
            f"Vai {_dia(par['ida'])}, volta {_dia(par['volta'])}",
            f"Companhias: {escape(', '.join(voo['companhias']))}"]


def _painel() -> str:
    return f"📊 Página de monitoramento:\n{config.PAINEL}"


def _ver_no_google(par: dict) -> list:
    return [_link("Ver este preço no Google Voos", par["link"])] if par["link"] else []


def texto_alerta(par: dict, voo: dict, quando: str) -> str:
    visto = datetime.fromisoformat(quando).astimezone(config.FUSO)
    linhas = [f"✈️ <b>Boa opção: {reais(voo['preco'])} para os dois</b>",
              *_onde(par, voo),
              f"É o menor preço que já vi. Visto em {visto:%d/%m às %Hh%M}."]
    for chega, sai in voo["troca_aeroporto"]:
        linhas.append(f"⚠️ Atenção, troca de aeroporto: chega em {config.APELIDOS.get(chega, chega)} "
                      f"e sai de {config.APELIDOS.get(sai, sai)}.")
    links = ([_link("Google Voos", par["link"])] if par["link"] else []) + _outros_sites(par, voo["aeroporto"])
    return "\n".join(linhas + ["", "Ver em: " + " · ".join(links),
                              "Nos outros sites o preço pode aparecer por pessoa ou só da ida: confira o total dos dois.",
                              "", _painel()])


def texto_inicio(leitura: dict) -> str:
    preco, par, voo = _mais_barato(leitura)
    return "\n".join(["✅ Tudo certo! O robô começou a vigiar as passagens.", "",
                      f"💰 <b>Melhor preço agora: {reais(preco)} para os dois</b>", *_onde(par, voo), *_ver_no_google(par), "",
                      f"Aviso quando aparecer um preço menor, até {reais(config.LIMITE)}. "
                      "Todo dia, por volta das 6h, mando um resumo.",
                      "Para parar, mande /parar. Para voltar, /ligar.", "", _painel()])


def _horarios_esperados(leituras: list, agora: datetime, desde) -> list:
    """Os horários das últimas 24 horas, sem cobrar o que veio antes da primeira leitura ou do /ligar."""
    if not leituras:
        return []
    primeira = (dia_de(leituras[0]), leituras[0]["horario"])
    if desde:
        ligado = datetime.fromisoformat(desde)
        primeira = max(primeira, (ligado.date(), ligado.hour))
    todos = [(d.date(), h) for d in (agora - timedelta(days=1), agora) for h in config.HORARIOS
             if agora - timedelta(days=1) < d.replace(hour=h, minute=0, second=0, microsecond=0) <= agora]
    return [e for e in todos if e >= primeira]


def _horas(horarios: list) -> str:
    textos = [f"{h}h" for h in horarios]
    return " e ".join([", ".join(textos[:-1]), textos[-1]] if len(textos) > 1 else textos)


def leu_algo(leitura: dict) -> bool:
    return any("voos" in p for p in leitura["pares"])


def texto_resumo(leituras: list, agora: datetime, desde=None) -> str:
    esperados = _horarios_esperados(leituras, agora, desde)
    recentes = {(dia_de(l), l["horario"]): l for l in leituras if (dia_de(l), l["horario"]) in esperados}
    feitas = {e: l for e, l in recentes.items() if leu_algo(l)}
    linhas = ["☀️ <b>Resumo das 6h</b>",
              f"Fiz {len(feitas)} de {len(esperados)} leituras nas últimas 24 horas."]
    linhas += [f"Faltou a leitura das {h}h." for d, h in esperados if (d, h) not in recentes]
    falhas = [e[1] for e in esperados if e in recentes and e not in feitas]
    if falhas:
        linhas.append(f"Tentei, mas às {_horas(falhas)} não consegui ver os preços.")
    erros = [p["erro"] for l in recentes.values() for p in l["pares"] if "erro" in p]
    if config.SEM_SALDO in erros:
        linhas.append("Acabaram as buscas grátis do mês. Volto a olhar quando elas forem renovadas.")
    elif any("erro" in p for l in feitas.values() for p in l["pares"]):
        linhas.append("Em alguma leitura não consegui ver todos os preços.")
    melhores = [(*achado, l["quando"]) for l in feitas.values() if (achado := _mais_barato(l))]
    if melhores:
        preco, par, voo, _ = min(melhores, key=lambda m: m[0])
        linhas += ["", f"💰 <b>Melhor preço: {reais(preco)} para os dois</b>", *_onde(par, voo), *_ver_no_google(par)]
    linhas += ["", "Menor preço por cidade:"]
    for codigo, cidade in config.AEROPORTOS.items():
        achados = [(v["preco"], l["quando"]) for l in feitas.values() for p in l["pares"]
                   for v in p.get("voos", []) if v["aeroporto"] == codigo]
        if achados:
            preco, quando = min(achados)
            linhas.append(f"{cidade}: {reais(preco)} (visto às {datetime.fromisoformat(quando).astimezone(config.FUSO):%Hh%M})")
        else:
            linhas.append(f"{cidade}: {'não encontrei voo' if feitas else 'não consegui ver'}")
    if feitas:
        linhas += ["", "Teve boa opção: veja a mensagem que mandei." if any(l.get("alerta") for l in feitas.values())
                   else "Nenhuma boa opção nova."]
    return "\n".join(linhas + ["", _painel()])


def teste_devido(leituras: list, agora: datetime, estado: dict) -> bool:
    return bool(leituras) and not estado["teste_enviado"] and (agora.date() - dia_de(leituras[0])).days >= config.DIAS_TESTE


def texto_teste(leituras: list) -> str:
    """Compara 0h, 2h e 5h de terça e quarta com o resto, sempre nas mesmas datas de viagem."""
    madrugada, resto = [], []
    for l in leituras:
        precos = [v["preco"] for p in l["pares"] if (p["ida"], p["volta"]) == config.SENTINELA for v in p.get("voos", [])]
        if precos:
            especial = dia_de(l).weekday() in (1, 2) and l["horario"] <= config.HORARIO_COMPLETO
            (madrugada if especial else resto).append(min(precos))
    if not madrugada or not resto:
        return "Teste da madrugada: não juntei preços suficientes para comparar."
    a, b = median(madrugada), median(resto)
    diferenca = (b - a) / b * 100
    conclusao = ("ficou praticamente igual" if abs(diferenca) < 1 else
                 f"ficou {abs(diferenca):.0f}% mais {'barata' if diferenca > 0 else 'cara'}")
    return (f"Teste da madrugada, depois de {config.DIAS_TESTE} dias: a madrugada de terça e quarta {conclusao}. "
            f"Preço típico: {reais(a)}, contra {reais(b)} nos outros horários. "
            "É um indício, não uma certeza.")
