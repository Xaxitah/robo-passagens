import tempfile
import unittest
from pathlib import Path

from robo.historico import carregar, estado_inicial, gravar
from robo.regras import boa_opcao, menor_da
from testes.apoio import leitura, leitura_com_erro, par


class TesteRegras(unittest.TestCase):
    def test_boa_opcao(self):
        casos = [(16000, 16500, True), (17000, 17500, True), (17001, 18000, False),
                 (16500, 16500, False), (16600, 16500, False), (15000, None, False)]
        for preco, menor, esperado in casos:
            with self.subTest(preco=preco, menor=menor):
                self.assertEqual(boa_opcao(leitura(preco), menor) is not None, esperado)

    def test_boa_opcao_devolve_o_mais_barato_entre_os_pares(self):
        l = leitura(16400)
        l["pares"].append(par(16100, volta="2027-07-29", aeroporto="BER"))
        achado = boa_opcao(l, 17000)
        self.assertEqual((achado["voo"]["preco"], achado["voo"]["aeroporto"], achado["par"]["volta"]),
                         (16100, "BER", "2027-07-29"))

    def test_leitura_com_erro_nao_tem_menor(self):
        self.assertIsNone(menor_da(leitura_com_erro()))
        self.assertIsNone(boa_opcao(leitura_com_erro(), 17000))

    def test_gravar_e_carregar(self):
        with tempfile.TemporaryDirectory() as d:
            pasta = Path(d) / "dados"
            self.assertEqual(carregar(pasta), ([], estado_inicial()))
            estado = {**estado_inicial(), "menor": 16000}
            gravar(pasta, [leitura(16000)], estado)
            self.assertEqual(carregar(pasta), ([leitura(16000)], estado))
            self.assertEqual(sorted(p.name for p in pasta.iterdir()), ["estado.json", "historico.json"])
