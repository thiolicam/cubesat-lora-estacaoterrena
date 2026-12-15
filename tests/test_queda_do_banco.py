"""Se o banco sair do ar (a internet cai, com o Atlas), nenhum pacote pode se perder."""
import os
import sys
import threading
import unittest
from unittest import mock

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(RAIZ, "server"))

import banco
import serial

import serial_bridge


class TestQuedaDoBanco(unittest.TestCase):
    def setUp(self):
        silencio = mock.patch("builtins.print")
        self.saida = silencio.start()
        self.addCleanup(silencio.stop)
        self.gravador = serial_bridge.Gravador(espera_s=0.01)

    def test_pacotes_da_queda_sao_gravados_depois_em_ordem_e_com_a_hora_da_recepcao(self):
        no_ar, tentou, gravados = threading.Event(), threading.Event(), []

        def gravar(_caminho, dados):
            if not no_ar.is_set():
                tentou.set()
                raise banco.ERROS_TEMPORARIOS[0]("fora do ar")
            gravados.append((dados["contador"], dados["data_hora"]))

        with mock.patch.object(serial_bridge, "gravador", self.gravador), \
                mock.patch.object(serial_bridge.banco, "gravar_pacote", gravar), \
                mock.patch.object(serial_bridge, "agora", side_effect=["12:00:00", "12:00:02", "12:00:04"]):
            for contador in (1, 2, 3):
                serial_bridge.salvar_no_banco({"contador": contador})
            self.assertTrue(tentou.wait(2))
            self.assertEqual(gravados, [])
            no_ar.set()
            self.assertEqual(self.gravador.encerrar(), 0)
        self.assertEqual(gravados, [(1, "12:00:00"), (2, "12:00:02"), (3, "12:00:04")])

    def test_erro_nos_dados_nao_segura_os_proximos(self):
        feitos = []
        self.gravador.adicionar(lambda: 1 / 0)
        self.gravador.adicionar(lambda: feitos.append("ok"))
        self.assertEqual(self.gravador.encerrar(), 0)
        self.assertEqual(feitos, ["ok"])

    def test_encerrar_informa_o_que_ficou_de_fora(self):
        def falhar():
            raise banco.ERROS_TEMPORARIOS[0]("fora do ar")

        self.gravador.adicionar(falhar)
        self.assertEqual(self.gravador.encerrar(limite_s=0.1), 1)

    def test_fila_de_comandos_nao_e_consultada_a_cada_linha(self):
        # Com o Atlas, uma consulta por linha atrasava a leitura em 1 s por pacote
        porta = mock.Mock()
        porta.readline.side_effect = [b"linha\n"] * 200 + [serial.SerialException("fim")]
        with mock.patch.object(serial_bridge.serial, "serial_for_url", return_value=porta), \
                mock.patch.object(serial_bridge, "atender_comandos") as consulta:
            with self.assertRaises(serial.SerialException):
                serial_bridge.atender_porta(None)
        self.assertEqual(consulta.call_count, 1)


if __name__ == "__main__":
    unittest.main()
