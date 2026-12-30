import json
import unittest
import urllib.error
from pathlib import Path
from unittest.mock import patch

from robo import leitor
from robo.leitor import ErroBusca, buscar, interpretar, saldo

RESPOSTA = json.loads((Path(__file__).parent / "dados/resposta.json").read_text(encoding="utf-8"))
PAR = ("2027-07-14", "2027-07-28")


class TesteLeitor(unittest.TestCase):
    def test_le_os_quatro_aeroportos(self):
        voos = interpretar(RESPOSTA, *PAR)
        menores = {a: min(v.preco for v in voos if v.aeroporto == a) for a in ("FRA", "HAJ", "HAM", "BER")}
        self.assertEqual(menores, {"FRA": 16012, "HAJ": 17107, "HAM": 17095, "BER": 17031})
        self.assertEqual((voos[0].saida, voos[0].escalas), ("2027-07-14 05:05", ("BSB", "LIS")))
        self.assertEqual([v.preco for v in voos], sorted(v.preco for v in voos))

    def test_troca_de_aeroporto(self):
        voos = interpretar(RESPOSTA, *PAR)
        self.assertEqual([(v.preco, v.troca_aeroporto) for v in voos if v.troca_aeroporto], [(16722, (("CGH", "GRU"),))])

    def test_voo_sem_preco_e_resposta_vazia(self):
        self.assertEqual(interpretar({"other_flights": [{"flights": []}]}, *PAR), [])
        self.assertEqual(interpretar({}, *PAR), [])

    def test_aeroporto_desconhecido_fica_de_fora(self):
        r = json.loads(json.dumps(RESPOSTA))
        r["other_flights"][0]["flights"][-1]["arrival_airport"]["id"] = "XXX"
        self.assertNotIn("XXX", {v.aeroporto for v in interpretar(r, *PAR)})

    def test_erro_nao_mostra_a_chave(self):
        with patch("urllib.request.urlopen", side_effect=urllib.error.URLError("https://x?api_key=SEGREDO")):
            with self.assertRaises(ErroBusca) as e:
                buscar("SEGREDO", *PAR)
        self.assertNotIn("SEGREDO", str(e.exception))
        self.assertIsNone(e.exception.__cause__)
        self.assertTrue(e.exception.__suppress_context__)

    def test_busca_devolve_voos_e_link(self):
        with patch.object(leitor, "_pedir", return_value=RESPOSTA) as p:
            voos, link = buscar("K", *PAR)
        self.assertEqual((len(voos), link), (6, "https://www.google.com/travel/flights?exemplo"))
        q = p.call_args.args[1]
        self.assertEqual((q["adults"], q["stops"], q["max_duration"], q["currency"], q["arrival_id"]),
                         (2, 3, 1560, "BRL", "FRA,HAJ,HAM,BER"))

    def test_sem_resultado_nao_e_erro_mas_recusa_e(self):
        vazio = {"error": "Google Flights hasn't returned any results for this query."}
        with patch.object(leitor, "_pedir", return_value=vazio):
            self.assertEqual(buscar("K", *PAR), ([], ""))
        with patch.object(leitor, "_pedir", return_value={"error": "Invalid API key SEGREDO"}):
            with self.assertRaises(ErroBusca) as e:
                buscar("SEGREDO", *PAR)
        self.assertNotIn("SEGREDO", str(e.exception))

    def test_resposta_torta_vira_erro_de_busca(self):
        for torta in ({"other_flights": [None]}, {"other_flights": "x"}, {"search_metadata": "x"}):
            with self.subTest(torta=torta), patch.object(leitor, "_pedir", return_value=torta):
                self.assertRaises(ErroBusca, buscar, "K", *PAR)

    def test_saldo(self):
        with patch.object(leitor, "_pedir", return_value={"total_searches_left": 249}):
            self.assertEqual(saldo("K"), 249)
        with patch.object(leitor, "_pedir", return_value={}):
            self.assertRaises(ErroBusca, saldo, "K")
