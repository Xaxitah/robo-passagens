import unittest

from robo.agenda import horario_devido, pares_do, resumo_devido
from robo.historico import estado_inicial
from testes.apoio import HOJE, h, lida


class TesteAgenda(unittest.TestCase):
    def test_horario_devido(self):
        self.assertEqual(horario_devido(h("00:07"), []), 0)
        self.assertEqual(horario_devido(h("02:35"), [lida(0)]), 2)
        self.assertIsNone(horario_devido(h("02:35"), [lida(0), lida(2)]))  # segunda chance não repete
        self.assertEqual(horario_devido(h("05:50"), [lida(0)]), 5)         # a das 2h foi descartada
        self.assertEqual(horario_devido(h("00:07"), [lida(0, dia="ontem")]), 0)
        self.assertEqual(horario_devido(h("23:59"), []), 18)

    def test_resumo(self):
        estado = estado_inicial()
        self.assertFalse(resumo_devido(h("05:59"), estado))
        self.assertTrue(resumo_devido(h("06:03"), estado))
        self.assertFalse(resumo_devido(h("06:33"), {**estado, "resumo_em": HOJE}))
        self.assertFalse(resumo_devido(h("12:07"), estado))

    def test_pares_e_saldo(self):
        self.assertEqual(pares_do(2, 100), [("2027-07-14", "2027-07-28")])
        self.assertEqual(len(pares_do(5, 100)), 4)
        self.assertEqual(pares_do(5, 2), [("2027-07-14", "2027-07-28"), ("2027-07-14", "2027-07-27")])
        self.assertEqual(pares_do(2, 0), [])
