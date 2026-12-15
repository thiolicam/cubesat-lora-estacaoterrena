"""Confere a comparacao entre configuracoes testadas uma de cada vez."""
import os
import sys
import unittest
from datetime import datetime, timedelta

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(RAIZ, "server"))

from comparar_configuracoes import gerar_comparacao, separar_blocos

INICIO = datetime(2026, 12, 15, 21, 0, 0)


def bloco(inicio_s, quantidade, rssi, receptor=1, frequencia=915.0, contador=0):
    return [{"contador": contador + i, "receptor_id": receptor, "frequencia_mhz": frequencia, "rssi": rssi + i % 2,
             "snr": 9.0, "validos": i + 1, "invalidos": 0,
             "data_hora": (INICIO + timedelta(seconds=inicio_s + 2 * i)).strftime("%Y-%m-%d %H:%M:%S")}
            for i in range(quantidade)]


class TestComparacao(unittest.TestCase):
    def test_repetir_a_mesma_configuracao_gera_outra_linha(self):
        pacotes = bloco(0, 60, -50) + bloco(130, 60, -60, receptor=2) + bloco(260, 60, -52)
        self.assertEqual([b[0]["receptor_id"] for b in separar_blocos(pacotes)], [1, 2, 1])

    def test_pausa_longa_separa_e_bloco_curto_e_ignorado(self):
        pacotes = bloco(0, 60, -50) + bloco(400, 10, -50) + bloco(800, 60, -50)
        self.assertEqual(len(separar_blocos(pacotes)), 2)

    def test_pontas_sao_descartadas(self):
        self.assertEqual(len(separar_blocos(bloco(0, 60, -50))[0]), 50)

    def test_tabela_mostra_diferenca_nome_e_perda(self):
        segundo = [p for p in bloco(130, 60, -60, receptor=2, frequencia=923.3) if p["contador"] != 30]
        texto = gerar_comparacao(bloco(0, 60, -50) + segundo, {"2": "Horizontal"})
        linha = texto.strip().splitlines()[-1]
        self.assertIn("| 2 | Horizontal | 923,3 | 49 de 50 | 98,0% |", linha)
        self.assertIn("| -10,0 |", linha)
        self.assertNotIn("Ganho", texto)

    def test_sem_dados(self):
        self.assertIn("Nenhum bloco", gerar_comparacao([]))


if __name__ == "__main__":
    unittest.main()
