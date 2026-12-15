"""Confere a analise do teste de alcance."""
import os
import sys
import unittest
import xml.dom.minidom
from datetime import datetime, timedelta

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(RAIZ, "server"))

from analisar_alcance import analisar, expoente_de_perda, gerar_grafico, gerar_relatorio, ler_ponto

INICIO = datetime(2026, 12, 15, 21, 0, 0)


def hora(segundos):
    return (INICIO + timedelta(seconds=segundos)).strftime("%Y-%m-%d %H:%M:%S")


def pacotes(inicio_s, quantidade, rssi, contador):
    return [{"contador": contador + i, "rssi": rssi, "snr": 9.0, "data_hora": hora(inicio_s + 2 * i)}
            for i in range(quantidade)]


def ponto(metros, inicio_s, fim_s, nome=""):
    return {"metros": metros, "inicio": hora(inicio_s), "fim": hora(fim_s), "nome": nome}


class TestAlcance(unittest.TestCase):
    def test_espaco_livre_perde_20_db_por_decada(self):
        dados = pacotes(0, 150, -40, 0) + pacotes(400, 150, -60, 200) + pacotes(800, 150, -80, 400)
        resultado = analisar(dados, [ponto(1, 0, 299), ponto(10, 400, 699), ponto(100, 800, 1099)])
        self.assertEqual([r["teoria"] for r in resultado], [-40, -60, -80])
        self.assertAlmostEqual(expoente_de_perda(resultado), 2.0)
        self.assertEqual([r["recebidos"] for r in resultado], [150, 150, 150])

    def test_ponto_sem_nenhum_pacote_aparece_com_zero(self):
        resultado = analisar(pacotes(0, 150, -40, 0), [ponto(2, 0, 299), ponto(200, 400, 700)])
        self.assertEqual((resultado[1]["recebidos"], resultado[1]["esperados"]), (0, 150))
        self.assertIn("| 0 de 150 | 0,0% | – |", gerar_relatorio(resultado))

    def test_perda_no_fim_do_ponto_tambem_conta(self):
        dados = pacotes(0, 150, -40, 0) + pacotes(400, 75, -90, 200)
        resultado = analisar(dados, [ponto(2, 0, 299), ponto(50, 400, 700)])
        self.assertAlmostEqual(resultado[1]["taxa"], 0.5, places=2)

    def test_religar_o_cubesat_nao_muda_o_intervalo(self):
        dados = pacotes(0, 100, -40, 500) + pacotes(600, 100, -60, 0)
        resultado = analisar(dados, [ponto(2, 0, 199), ponto(10, 600, 799)])
        self.assertEqual([r["esperados"] for r in resultado], [100, 100])

    def test_ponto_mais_proximo_repetido_usa_a_media(self):
        dados = pacotes(0, 100, -40, 0) + pacotes(400, 100, -62, 200) + pacotes(800, 100, -44, 400)
        resultado = analisar(dados, [ponto(1, 0, 199), ponto(10, 400, 599), ponto(1, 800, 999)])
        self.assertEqual([r["teoria"] for r in resultado], [-42, -62, -42])

    def test_sem_dados(self):
        self.assertEqual(analisar([], [ponto(2, 0, 299)]), [])
        self.assertIn("Nenhum pacote", gerar_relatorio([]))
        self.assertIsNone(gerar_grafico([]))

    def test_le_o_ponto_digitado(self):
        lido = ler_ponto("2,5=18:50-18:55:30;Sala", "2026-12-15")
        self.assertEqual((lido["metros"], lido["nome"]), (2.5, "Sala"))
        duracao = datetime.fromisoformat(lido["fim"]) - datetime.fromisoformat(lido["inicio"])
        self.assertEqual(duracao.total_seconds(), 330)
        for errado in ("10=18:55-18:50", "0=18:50-18:55", "abc"):
            with self.assertRaises(ValueError):
                ler_ponto(errado, "2026-12-15")

    def test_grafico_valido_mesmo_com_ponto_sem_sinal(self):
        resultado = analisar(pacotes(0, 150, -40, 0), [ponto(2, 0, 299), ponto(200, 400, 700)])
        grafico = gerar_grafico(resultado)
        xml.dom.minidom.parseString(grafico)
        self.assertEqual(grafico.count('r="7"'), 1)


if __name__ == "__main__":
    unittest.main()
