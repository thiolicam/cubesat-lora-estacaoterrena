"""Configura o MongoDB Atlas: pede a senha, testa a conexão e só então grava o .env.

Uso: python server/configurar_atlas.py USUARIO ENDERECO.mongodb.net
A senha não aparece na tela, e o .env fica fora do Git.
"""
import getpass
import os
import sys
from urllib.parse import quote_plus

from pymongo import MongoClient
from pymongo.errors import OperationFailure, PyMongoError

from banco_mongo import ARQUIVO_ENV

VARIAVEL = "ESTACAO_MONGO_URI"


def montar_uri(usuario, senha, endereco):
    # Caracteres como @ e / na senha quebrariam o endereço sem a conversão
    return f"mongodb+srv://{quote_plus(usuario)}:{quote_plus(senha)}@{endereco}/?retryWrites=true&w=majority"


def gravar_env(uri, arquivo=ARQUIVO_ENV):
    """Troca só a linha do endereço; o resto do arquivo é mantido."""
    linhas = []
    if os.path.exists(arquivo):
        with open(arquivo, encoding="utf-8-sig") as atual:
            linhas = [l for l in atual.read().splitlines() if l.partition("=")[0].strip() != VARIAVEL]
    with open(arquivo, "w", encoding="utf-8") as novo:
        novo.write("\n".join([*linhas, f"{VARIAVEL}={uri}"]) + "\n")


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    usuario, endereco = sys.argv[1], sys.argv[2]
    print(f"Conectar ao Atlas em {endereco} com o usuário {usuario}.")
    senha = getpass.getpass("Cole a senha do banco e tecle Enter (ela não aparece na tela): ").strip()
    if not senha:
        sys.exit("Nenhuma senha informada; nada foi alterado.")
    uri = montar_uri(usuario, senha, endereco)
    print("Testando a conexão...")
    try:
        MongoClient(uri, serverSelectionTimeoutMS=15000).admin.command("ping")
    except OperationFailure:
        sys.exit("O Atlas recusou o usuário ou a senha. Nada foi alterado; rode de novo.")
    except PyMongoError as erro:
        sys.exit(f"Sem conexão ({type(erro).__name__}). Confira a internet e se o IP desta rede está "
                 "liberado em Network Access. Nada foi alterado.")
    gravar_env(uri)
    print("Conectado! O endereço foi salvo no .env, e o projeto já usa o Atlas.")


if __name__ == "__main__":
    main()
