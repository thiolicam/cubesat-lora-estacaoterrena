"""A ponte nao pode gravar pacotes de uma placa que esta com outro firmware."""
import json
import os
import sys
import unittest
from unittest import mock

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(RAIZ, "server"))

import serial_bridge


class TestOutroFirmware(unittest.TestCase):
    def processar(self, dados):
        with mock.patch.object(serial_bridge, "salvar_no_banco") as salvar, \
                mock.patch.object(serial_bridge, "publicar") as publicar, \
                mock.patch("builtins.print") as saida:
            serial_bridge.processar_linha(None, json.dumps(dados))
        return salvar, publicar, " ".join(str(c.args[0]) for c in saida.call_args_list)

    def test_formato_desconhecido_e_ignorado_com_aviso(self):
        # Linha vista na bancada em 15/12/2026
        salvar, publicar, saida = self.processar({
            "equipe": 5, "contador": 410, "bateria": 12.3, "temperatura": 24.21, "rssi": -33, "snr": 9.75,
        })
        salvar.assert_not_called()
        publicar.assert_not_called()
        self.assertIn("cubesat_id, tipo", saida)

    def test_pacote_do_projeto_e_gravado_mesmo_com_contador_zero(self):
        salvar, publicar, _ = self.processar({"cubesat_id": 1, "tipo": 1, "contador": 0, "rssi": -30})
        salvar.assert_called_once()
        publicar.assert_called_once()


if __name__ == "__main__":
    unittest.main()
