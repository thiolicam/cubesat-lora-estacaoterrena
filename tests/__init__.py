"""Os testes que conferem o banco por dentro usam o SQLite.

As duas versões do banco são comparadas em test_banco_contrato.py, que roda o MongoDB à parte.
Definido aqui, antes de qualquer import, também vale para os processos que os testes iniciam.
"""
import os

os.environ.setdefault("ESTACAO_BANCO", "sqlite")
# Os testes criam e apagam bancos: nunca podem usar o endereço do Atlas que estiver no .env
os.environ["ESTACAO_MONGO_URI"] = "mongodb://127.0.0.1:27017"
