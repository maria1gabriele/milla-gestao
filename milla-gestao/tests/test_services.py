
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from services import cents, integer, name_value


class TestServices(unittest.TestCase):

    def test_converte_preco_com_virgula(self):
        self.assertEqual(cents("12,50"), 1250)

    def test_rejeita_preco_negativo(self):
        with self.assertRaises(ValueError):
            cents("-5")

    def test_valida_quantidade_inteira(self):
        self.assertEqual(integer("10", "Quantidade", 1), 10)

    def test_rejeita_quantidade_zero(self):
        with self.assertRaises(ValueError):
            integer("0", "Quantidade", 1)

    def test_remove_espacos_do_nome(self):
        self.assertEqual(name_value("  Café  "), "Café")

    def test_rejeita_nome_vazio(self):
        with self.assertRaises(ValueError):
            name_value("")


if __name__ == "__main__":
    unittest.main()
