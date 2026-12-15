"""Confere de onde vem o endereco do MongoDB: ambiente, .env ou o padrao local."""
import os
import sys
import tempfile
import unittest
from unittest import mock

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(RAIZ, "server"))

import banco_mongo
import configurar_atlas

NUVEM = "mongodb+srv://u:a=b@exemplo.mongodb.net/?retryWrites=true&w=majority"


class TestEnderecoMongo(unittest.TestCase):
    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.arquivo = os.path.join(pasta.name, ".env")

    def ler(self, conteudo=None, ambiente=""):
        if conteudo is not None:
            with open(self.arquivo, "w", encoding="utf-8-sig") as arquivo:
                arquivo.write(conteudo)
        with mock.patch.dict(os.environ, {"ESTACAO_MONGO_URI": ambiente}):
            return banco_mongo.ler_uri(self.arquivo)

    def test_sem_nada_usa_o_local(self):
        self.assertEqual(self.ler(), "mongodb://127.0.0.1:27017")

    def test_env_com_comentario_aspas_e_igual_no_valor(self):
        self.assertEqual(self.ler(f'# comentario\nOUTRA=1\nESTACAO_MONGO_URI="{NUVEM}"\n'), NUVEM)

    def test_ambiente_vale_mais_que_o_env(self):
        self.assertEqual(self.ler(f"ESTACAO_MONGO_URI={NUVEM}", "mongodb://outro"), "mongodb://outro")

    def test_configurador_grava_senha_com_simbolos_e_mantem_o_resto(self):
        self.ler("OUTRA=1\nESTACAO_MONGO_URI=antigo\n")
        uri = configurar_atlas.montar_uri("ana", "p@s/s:1", "c.mongodb.net")
        configurar_atlas.gravar_env(uri, self.arquivo)
        self.assertIn("ana:p%40s%2Fs%3A1@c.mongodb.net", self.ler())
        with open(self.arquivo, encoding="utf-8") as arquivo:
            conteudo = arquivo.read()
        self.assertIn("OUTRA=1", conteudo)
        self.assertNotIn("antigo", conteudo)

    def test_testes_nunca_usam_a_nuvem(self):
        self.assertFalse(banco_mongo.NA_NUVEM)


if __name__ == "__main__":
    unittest.main()
