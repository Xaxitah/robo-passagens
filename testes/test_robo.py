import io
import json
import tempfile
import unittest
import urllib.error
from contextlib import redirect_stderr, redirect_stdout
from datetime import timedelta
from pathlib import Path
from unittest.mock import patch

from robo.__main__ import rodar
from robo.historico import carregar, estado_inicial, gravar
from robo.leitor import ErroBusca, Voo
from robo.telegram import Telegram
from testes.apoio import h, leitura


class LeitorFalso:
    def __init__(self, preco=16012, saldo=200, falha=()):
        self.preco, self._saldo, self.falha, self.buscas = preco, saldo, falha, []

    def saldo(self, chave):
        if self._saldo is None:
            raise ErroBusca("fora do ar")
        return self._saldo

    def buscar(self, chave, ida, volta):
        self.buscas.append((ida, volta))
        if (ida, volta) in self.falha:
            raise ErroBusca("fora do ar")
        voos = [Voo(a, ida, volta, p, "2027-07-14 05:05", "2027-07-15 12:30", 1525, ("BSB",), ("LATAM",), ())
                for a, p in (("FRA", self.preco), ("FRA", self.preco + 500), ("HAJ", self.preco + 1000))]
        return voos, "https://google/x?a=1&b=2"


class TelegramFalso:
    def __init__(self):
        self.enviadas, self.funciona, self.recebidos, self.confirmados = [], True, [], None

    def enviar(self, texto):
        if self.funciona:
            self.enviadas.append(texto)
        return self.funciona

    def comandos(self, lidos):
        return [c for i, c in self.recebidos if i not in lidos], [i for i, _ in self.recebidos]

    def confirmar(self, lidos):
        self.confirmados = lidos


class TesteRobo(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.pasta, self.leitor, self.tg = Path(d.name), LeitorFalso(), TelegramFalso()

    def rodar(self, hora, dia="2027-01-05"):
        with redirect_stdout(io.StringIO()):
            self.certo = rodar(h(hora, dia), self.pasta, self.leitor, self.tg, "K", espera=0)
        self.leituras, self.estado = carregar(self.pasta)

    def test_primeira_leitura_nao_alerta(self):
        self.rodar("00:07")
        self.assertEqual(len(self.tg.enviadas), 1)
        self.assertTrue(self.tg.enviadas[0].startswith("✅ Tudo certo"))
        self.assertIn("R$ 16.012", self.tg.enviadas[0])
        self.assertEqual(self.estado["menor"], 16012)

    def test_queda_alerta_uma_vez(self):
        self.rodar("00:07")
        self.leitor.preco = 15900
        self.rodar("02:07")
        self.rodar("02:35")
        alertas = [m for m in self.tg.enviadas if "Boa opção" in m]
        self.assertEqual((len(alertas), len(self.leitor.buscas), self.estado["menor"]), (1, 2, 15900))
        for trecho in ("R$ 15.900 para os dois", "Campo Grande → Frankfurt", "Vai 14/07, volta 28/07",
                       "Visto em 05/01 às 02h07", "por pessoa ou só da ida", "https://google/x?a=1&amp;b=2"):
            self.assertIn(trecho, alertas[0])

    def test_toda_mensagem_de_preco_diz_onde_e_leva_ao_painel(self):
        self.rodar("00:07")
        self.leitor.preco = 15900
        self.rodar("02:07")
        self.rodar("06:03")
        inicio, alerta, resumo = self.tg.enviadas
        for mensagem in (inicio, alerta, resumo):
            for trecho in ("Campo Grande → Frankfurt", "Vai 14/07, volta 28/07", "Companhias: ",
                           'href="https://google/x?a=1&amp;b=2"',
                           "Página de monitoramento:\nhttps://xaxitah.github.io/robo-passagens/"):
                self.assertIn(trecho, mensagem)
        self.assertIn("Melhor preço: R$ 15.900 para os dois", resumo)
        self.assertLess(resumo.index("Melhor preço"), resumo.index("Hannover:"))

    def test_alerta_avisa_troca_de_aeroporto(self):
        self.rodar("00:07")
        original = self.leitor.buscar

        def com_troca(*a):
            voos, link = original(*a)
            return [Voo(**{**voos[0].__dict__, "preco": 15000, "troca_aeroporto": (("CGH", "GRU"),)})], link
        self.leitor.buscar = com_troca
        self.rodar("02:07")
        self.assertIn("troca de aeroporto: chega em Congonhas e sai de Guarulhos", self.tg.enviadas[-1])

    def test_parado_nao_busca_nem_envia(self):
        self.rodar("00:07")
        self.tg.recebidos = [(10, "/parar")]
        self.rodar("02:07")
        self.rodar("06:03")
        self.assertEqual((len(self.leitor.buscas), len(self.tg.enviadas)), (1, 2))
        self.assertIn("parei", self.tg.enviadas[1])
        self.tg.recebidos.append((11, "/ligar"))
        self.rodar("12:07")
        self.assertEqual(len(self.leitor.buscas), 2)
        self.assertIn("voltei", self.tg.enviadas[2])

    def test_falha_do_telegram_fica_na_fila(self):
        self.tg.funciona = False
        self.rodar("00:07")
        self.assertEqual(len(self.estado["fila"]), 1)
        self.tg.funciona = True
        self.rodar("00:35")
        self.assertEqual((len(self.tg.enviadas), self.estado["fila"]), (1, []))

    def test_queda_no_meio_do_envio_nao_perde_o_alerta(self):
        self.rodar("00:07")
        self.leitor.preco = 15900
        original, self.tg.enviar = self.tg.enviar, lambda texto: 1 / 0
        with self.assertRaises(ZeroDivisionError):
            self.rodar("02:07")
        self.tg.enviar = original
        self.rodar("02:37")
        self.assertEqual(len(self.leitor.buscas), 2)
        self.assertIn("Boa opção", self.tg.enviadas[-1])

    def test_resumo_diz_o_que_faltou(self):
        for hora in ("12:07", "18:07"):
            self.rodar(hora, "2027-01-04")
        self.rodar("00:07")
        self.rodar("05:07")
        self.rodar("06:03")
        self.rodar("06:33")
        resumos = [m for m in self.tg.enviadas if "Resumo" in m]
        self.assertEqual(len(resumos), 1)
        for trecho in ("4 de 5", "Faltou a leitura das 2h", "Frankfurt: R$ 16.012", "Berlim: não encontrei voo"):
            self.assertIn(trecho, resumos[0])

    def test_resumo_do_primeiro_dia_nao_cobra_o_passado(self):
        self.rodar("05:20")
        self.rodar("06:03")
        self.assertIn("1 de 1", self.tg.enviadas[-1])
        self.assertNotIn("Faltou", self.tg.enviadas[-1])

    def test_leitura_com_erro_continua(self):
        self.leitor.falha = {("2027-07-14", "2027-07-27")}
        self.rodar("05:07")
        self.rodar("05:37")
        self.assertEqual(len(self.leitor.buscas), 4)
        self.assertEqual([("erro" in p) for p in self.leituras[0]["pares"]], [False, True, False, False])
        self.rodar("06:03")
        self.assertIn("não consegui ver todos os preços", self.tg.enviadas[-1])

    def test_sem_saldo_ou_servico_fora_do_ar(self):
        self.leitor._saldo = 2
        self.rodar("05:07")
        self.assertEqual(len(self.leitor.buscas), 2)
        self.assertIn("acabaram", self.leituras[0]["pares"][3]["erro"])
        self.leitor._saldo = None
        self.rodar("12:07")
        self.assertEqual(len(self.leituras), 1)  # nada foi cobrado: a segunda chance tenta de novo
        self.rodar("12:37")
        self.assertEqual(len(self.leitor.buscas), 2)
        self.assertEqual(self.leituras[1]["pares"][0]["erro"], "não consegui ver")
        self.assertFalse(self.certo)

    def test_saldo_falha_uma_vez_e_a_segunda_chance_le(self):
        self.leitor._saldo = None
        self.rodar("05:07")
        self.leitor._saldo = 200
        self.rodar("05:37")
        self.assertEqual((len(self.leituras), len(self.leitor.buscas), self.certo), (1, 4, True))

    def test_resumo_nao_confunde_falha_com_falta_de_voo(self):
        self.rodar("00:07")
        self.leitor._saldo = 0
        for hora in ("02:07", "05:07"):
            self.rodar(hora)
        self.rodar("06:03")
        for trecho in ("1 de 3", "às 2h e 5h não consegui ver", "Acabaram as buscas grátis"):
            self.assertIn(trecho, self.tg.enviadas[-1])
        self.rodar("06:03", "2027-01-07")
        self.assertIn("Frankfurt: não consegui ver", self.tg.enviadas[-1])
        self.assertNotIn("não encontrei voo", self.tg.enviadas[-1])

    def test_resumo_mostra_a_hora_real(self):
        self.rodar("05:41")
        self.rodar("06:03")
        self.assertIn("Frankfurt: R$ 16.012 (visto às 05h41)", self.tg.enviadas[-1])

    def test_parar_funciona_com_numeracao_reiniciada(self):
        self.tg.recebidos = [(900000000, "/start")]
        self.rodar("00:07")
        self.tg.recebidos = [(1234, "/parar")]
        self.rodar("02:07")
        self.assertTrue(self.estado["parado"])
        self.assertEqual(self.tg.confirmados, [1234])

    def test_toda_ordem_recebe_resposta(self):
        self.tg.recebidos = [(1, "/parar"), (2, "/ligar")]
        self.rodar("00:07")
        self.assertIn("voltei", self.tg.enviadas[0])

    def test_depois_de_ligar_o_resumo_nao_cobra_a_parada(self):
        self.rodar("12:07", "2027-01-03")
        self.tg.recebidos = [(1, "/parar")]
        self.rodar("18:07", "2027-01-03")
        self.tg.recebidos = [(2, "/ligar")]
        self.rodar("05:07")
        self.rodar("06:03")
        self.assertIn("1 de 1", self.tg.enviadas[-1])

    def test_parado_da_sinal_de_vida_por_mes(self):
        self.tg.recebidos = [(1, "/parar")]
        self.rodar("00:07")
        antes = self.estado
        self.rodar("02:07")
        self.assertEqual(self.estado, antes)
        self.rodar("00:07", "2027-02-01")
        self.assertNotEqual(self.estado, antes)

    def test_fila_cheia_descarta_resumo_antes_de_alerta(self):
        self.tg.funciona = False
        self.rodar("00:07")
        self.leitor.preco = 15900
        self.rodar("02:07")
        for d in range(5, 20):
            self.rodar("06:03", f"2027-01-{d:02d}")
        self.assertEqual(len(self.estado["fila"]), 10)
        self.assertIn("Boa opção", "".join(self.estado["fila"]))
        self.assertFalse(self.certo)

    def test_guarda_so_o_mais_barato_de_cada_aeroporto(self):
        self.rodar("00:07")
        self.assertEqual([(v["aeroporto"], v["preco"]) for v in self.leituras[0]["pares"][0]["voos"]],
                         [("FRA", 16012), ("HAJ", 17012)])

    def test_teste_da_madrugada(self):
        inicio = h("00:07", "2027-01-05")
        historico = []
        for d in range(28):
            for hora in (0, 2, 5, 12, 18):
                q = (inicio + timedelta(days=d)).replace(hour=hora)
                historico.append(leitura(15000 if q.weekday() in (1, 2) and hora <= 5 else 16000, q, hora))
        gravar(self.pasta, historico, {**estado_inicial(), "menor": 15000})
        self.rodar("23:50", "2027-02-01")
        self.assertFalse(self.tg.enviadas)
        self.rodar("00:07", "2027-02-02")
        self.rodar("00:37", "2027-02-02")
        self.assertEqual(len(self.tg.enviadas), 1)
        for trecho in ("indício", "R$ 15.000", "R$ 16.000", "mais barata"):
            self.assertIn(trecho, self.tg.enviadas[0])
        self.assertIn("indício", json.loads((self.pasta / "teste.json").read_text(encoding="utf-8"))["texto"])


class TesteTelegram(unittest.TestCase):
    def test_erro_do_telegram_nao_mostra_o_token(self):
        saida = io.StringIO()
        with redirect_stdout(saida), redirect_stderr(saida), \
                patch("urllib.request.urlopen", side_effect=urllib.error.URLError("https://api/botTOKEN/x")):
            t = Telegram("TOKEN", "123")
            self.assertFalse(t.enviar("oi"))
            self.assertEqual(t.comandos([7]), ([], []))
        self.assertNotIn("TOKEN", saida.getvalue())

    def test_comandos_ignoram_outras_conversas(self):
        t = Telegram("T", "123")
        def m(i, conversa, texto):
            return {"update_id": i, "message": {"chat": {"id": conversa}, "text": texto}}
        resposta = {"ok": True, "result": [m(1, 999, "/parar"), m(2, 123, "/Ligar@robo_bot agora"),
                                           {"update_id": 3}, m(4, 123, "oi")]}
        with patch.object(t, "_pedir", return_value=resposta):
            self.assertEqual(t.comandos([]), (["/ligar"], [1, 2, 3, 4]))
            self.assertEqual(t.comandos([2]), ([], [1, 2, 3, 4]))

    def test_texto_recusado_vai_sem_formatacao(self):
        t = Telegram("T", "123")
        recusa = {"ok": False, "error_code": 400, "description": "Bad Request: can't parse entities"}
        with patch.object(t, "_pedir", side_effect=[recusa, {"ok": True}]) as p:
            self.assertTrue(t.enviar("<b>oi</b> &amp; tchau"))
        self.assertEqual(p.call_args.args[1]["text"], "oi & tchau")
        self.assertNotIn("parse_mode", p.call_args.args[1])

    def test_erro_do_telegram_diz_o_motivo_sem_o_token(self):
        saida, corpo = io.StringIO(), io.BytesIO(b'{"ok":false,"error_code":403,"description":"Forbidden: bot was blocked by the user"}')
        erro = urllib.error.HTTPError("https://api/botTOKEN/x", 403, "x", {}, corpo)
        with redirect_stdout(saida), patch("urllib.request.urlopen", side_effect=erro):
            self.assertFalse(Telegram("TOKEN", "123").enviar("oi"))
        self.assertIn("403", saida.getvalue())
        self.assertNotIn("TOKEN", saida.getvalue())
