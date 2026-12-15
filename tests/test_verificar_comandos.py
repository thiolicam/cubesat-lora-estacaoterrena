"""O verificador da campanha final, com um CubeSat de mentira e relógio simulado."""
import os
import sys
import unittest
from datetime import datetime, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "server"))
from verificar_comandos import Verificador, intervalo_medio, tabela


class CubeSatFalso:
    """Faz o papel da API e do relógio: o tempo só anda quando o verificador dorme."""

    def __init__(self, ligado=True, obedece=True):
        self.ligado, self.obedece = ligado, obedece
        self.agora, self.proximo = 0.0, 2.0
        self.intervalo, self.periodico, self.contador = 2, True, 500
        self.recebidos, self.comandos = [], []

    def transmitir(self, momento):
        hora = datetime(2026, 12, 15, 19) + timedelta(seconds=int(momento))
        self.recebidos.append({"data_hora": f"{hora:%Y-%m-%d %H:%M:%S}", "contador": self.contador})
        self.contador += 1

    def dormir(self, duracao):
        self.agora += duracao
        while self.ligado and self.periodico and self.proximo <= self.agora:
            self.transmitir(self.proximo)
            self.proximo += self.intervalo

    def relogio(self):
        return self.agora

    def pacotes(self):
        return self.recebidos[-20:]

    def enviar(self, codigo, parametro=0):
        self.comandos.append((codigo, parametro, self.agora))
        if self.ligado and self.obedece:
            if codigo == 1:
                self.transmitir(self.agora)
            elif codigo == 2:
                self.intervalo = parametro
            elif codigo == 3:
                self.periodico = parametro == 1
            elif codigo == 4:
                self.contador, self.intervalo, self.periodico = 0, 2, True
            self.proximo = self.agora + self.intervalo
        return len(self.comandos)

    def estado(self, comando_id):
        if self.ligado:
            return "confirmado"
        return "sem_resposta" if self.agora - self.comandos[comando_id - 1][2] >= 10 else "enviado"


def verificar(cubesat):
    return Verificador(cubesat, cubesat.dormir, cubesat.relogio)


class TestVerificarComandos(unittest.TestCase):
    def test_aprova_um_cubesat_que_obedece(self):
        linhas = verificar(CubeSatFalso()).funcoes_7_a_10()
        self.assertEqual([linha[0] for linha in linhas], [7, 8, 9, 10])
        self.assertTrue(all(linha[2] for linha in linhas), tabela(linhas))

    def test_confirmar_sem_executar_reprova(self):
        linhas = verificar(CubeSatFalso(obedece=False)).funcoes_7_a_10()
        self.assertFalse(any(linha[2] for linha in linhas), tabela(linhas))

    def test_uma_falha_no_meio_ainda_devolve_o_cubesat_ao_normal(self):
        cubesat = CubeSatFalso()
        chamadas = []

        def falhar():
            chamadas.append(1)
            raise OSError("dashboard fora do ar")

        cubesat.pacotes = falhar
        with self.assertRaises(OSError):
            verificar(cubesat).funcoes_7_a_10()
        self.assertEqual(cubesat.comandos[-1][0], 4)
        self.assertTrue(cubesat.periodico)

    def test_sem_resposta_com_o_cubesat_desligado(self):
        (linha,) = verificar(CubeSatFalso(ligado=False)).funcao_11()
        self.assertTrue(linha[2], linha)

    def test_funcao_11_exige_o_cubesat_desligado(self):
        cubesat = CubeSatFalso()
        with self.assertRaises(SystemExit):
            verificar(cubesat).funcao_11()
        self.assertEqual(cubesat.comandos, [])

    def test_pacote_perdido_nao_altera_o_intervalo_medido(self):
        pacotes = [{"data_hora": "2026-12-15 19:00:00", "contador": 10},
                   {"data_hora": "2026-12-15 19:00:15", "contador": 13}]
        self.assertEqual(intervalo_medio(pacotes), 5)


if __name__ == "__main__":
    unittest.main()
