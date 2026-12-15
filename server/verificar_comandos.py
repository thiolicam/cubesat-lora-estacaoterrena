"""Testa os comandos com o sistema ligado e escreve as linhas da campanha final (funções 7 a 11).

Precisa da ponte e do dashboard rodando, e envia comandos de verdade: não use durante um ensaio.
Uso: python server/verificar_comandos.py                  (funções 7 a 10)
     python server/verificar_comandos.py --sem-cubesat    (função 11, com o CubeSat desligado)
"""
import argparse
import json
import sys
import time
import urllib.request
from datetime import datetime

from banco_comum import CONFIRMADO, ENVIADO, FORMATO_DATA, PENDENTE, SEM_RESPOSTA
from protocolo import CMD_ALTERAR_INTERVALO, CMD_ENVIO_PERIODICO, CMD_REINICIAR, CMD_SOLICITAR_TELEMETRIA

CONSULTA_S = 0.5
LIMITE_RESPOSTA_S = 45  # a ponte desiste de um comando parado em 30 s, mais a espera do ACK
FOLGA_S = 3  # tempo para um pacote já transmitido chegar ao banco
INTERVALO_PADRAO_S = 2
INTERVALO_TESTE_S = 5


class Api:
    def __init__(self, endereco):
        self.endereco = endereco.rstrip("/")

    def _pedir(self, caminho, dados=None):
        corpo = None if dados is None else json.dumps(dados).encode()
        pedido = urllib.request.Request(
            self.endereco + caminho, data=corpo, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(pedido, timeout=30) as resposta:
            return json.load(resposta)

    def pacotes(self):
        """Os últimos 20, do mais antigo para o mais novo, seja qual for a ordem da API."""
        return sorted(self._pedir("/api/telemetria/historico"), key=lambda p: p["data_hora"])

    def enviar(self, codigo, parametro=0):
        return self._pedir("/api/comandos", {"codigo": codigo, "parametro": parametro})["id"]

    def estado(self, comando_id):
        return next((c["estado"] for c in self._pedir("/api/comandos") if c["id"] == comando_id), None)


def chave(pacote):
    return pacote["data_hora"], pacote["contador"], pacote.get("receptor_id")


def intervalo_medio(pacotes):
    """Segundos entre pacotes; desconta os que faltaram, pela diferença entre os contadores."""
    if len(pacotes) < 2:
        return None
    primeiro, ultimo = pacotes[0], pacotes[-1]
    passos = ultimo["contador"] - primeiro["contador"]
    if passos <= 0:
        return None
    inicio, fim = (datetime.strptime(p["data_hora"], FORMATO_DATA) for p in (primeiro, ultimo))
    return (fim - inicio).total_seconds() / passos


def segundos(valor):
    return "sem medida" if valor is None else f"{valor:.1f} s".replace(".", ",")


class Verificador:
    def __init__(self, api, dormir=time.sleep, relogio=time.monotonic):
        self.api, self.dormir, self.relogio = api, dormir, relogio

    def comandar(self, codigo, parametro=0):
        """Envia e espera o desfecho; devolve (estado, segundos)."""
        inicio = self.relogio()
        comando_id = self.api.enviar(codigo, parametro)
        while True:
            estado = self.api.estado(comando_id)
            passou = self.relogio() - inicio
            if estado not in (PENDENTE, ENVIADO) or passou > LIMITE_RESPOSTA_S:
                return estado, passou
            self.dormir(CONSULTA_S)

    def observar(self, duracao_s):
        """Os pacotes que chegam a partir de agora."""
        antes = {chave(p) for p in self.api.pacotes()}
        self.dormir(duracao_s)
        return [p for p in self.api.pacotes() if chave(p) not in antes]

    def funcoes_7_a_10(self):
        linhas = []
        try:
            # Sem os pacotes periódicos, o único que pode chegar é o solicitado
            desativar, _ = self.comandar(CMD_ENVIO_PERIODICO, 0)
            self.dormir(FOLGA_S)
            parado = self.observar(10)

            antes = {chave(p) for p in self.api.pacotes()}
            solicitar, demora = self.comandar(CMD_SOLICITAR_TELEMETRIA)
            self.dormir(FOLGA_S)
            solicitados = [p for p in self.api.pacotes() if chave(p) not in antes]
            linhas.append((7, "Solicitar telemetria", solicitar == CONFIRMADO and len(solicitados) == 1 and not parado,
                           f"{solicitar} em {segundos(demora)}; {len(solicitados)} pacote(s), "
                           "com o envio periódico desativado"))

            ativar, _ = self.comandar(CMD_ENVIO_PERIODICO, 1)
            retomado = self.observar(10)
            linhas.append((8, "Desativar e ativar envio",
                           desativar == ativar == CONFIRMADO and not parado and len(retomado) >= 2,
                           f"desativar: {desativar}, {len(parado)} pacotes em 10 s; "
                           f"ativar: {ativar}, {len(retomado)} pacotes em 10 s"))

            alterar, _ = self.comandar(CMD_ALTERAR_INTERVALO, INTERVALO_TESTE_S)
            self.dormir(FOLGA_S)
            lentos = self.observar(26)
            medio = intervalo_medio(lentos)
            linhas.append((9, "Alterar intervalo",
                           alterar == CONFIRMADO and medio is not None and abs(medio - INTERVALO_TESTE_S) <= 0.6,
                           f"{alterar}; {len(lentos)} pacotes em 26 s, um a cada {segundos(medio)}"))
        finally:
            # Também devolve o CubeSat ao normal se algum passo falhar
            reiniciar, _ = self.comandar(CMD_REINICIAR)
        self.dormir(FOLGA_S)
        depois = self.observar(14)
        medio = intervalo_medio(depois)
        primeiro = depois[0]["contador"] if depois else None
        linhas.append((10, "Reiniciar sistema simulado",
                       reiniciar == CONFIRMADO and primeiro is not None and primeiro <= 5
                       and medio is not None and abs(medio - INTERVALO_PADRAO_S) <= 0.4,
                       f"{reiniciar}; contador em {primeiro} logo depois, um pacote a cada {segundos(medio)}"))
        return linhas

    def funcao_11(self):
        if self.observar(8):
            raise SystemExit("Ainda chegam pacotes: desligue o CubeSat e tente de novo.")
        estado, demora = self.comandar(CMD_SOLICITAR_TELEMETRIA)
        return [(11, "Comando sem resposta", estado == SEM_RESPOSTA and 9 <= demora <= 16,
                 f"{estado} em {segundos(demora)}, com o CubeSat desligado")]


def tabela(linhas):
    texto = ["| # | Função | Resultado | Evidência |", "|---|---|---|---|"]
    for numero, nome, passou, evidencia in linhas:
        texto.append(f"| {numero} | {nome} | {'Aprovado' if passou else 'Reprovado'} | {evidencia} |")
    return "\n".join(texto)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--endereco", default="http://127.0.0.1:5000", help="endereço do dashboard")
    parser.add_argument("--sem-cubesat", action="store_true", help="testa só a função 11, com o CubeSat desligado")
    args = parser.parse_args()

    verificador = Verificador(Api(args.endereco))
    print("Testando; leva cerca de " + ("30 segundos..." if args.sem_cubesat else "2 minutos..."), flush=True)
    linhas = verificador.funcao_11() if args.sem_cubesat else verificador.funcoes_7_a_10()
    print(f"\n{datetime.now():%d/%m/%Y %H:%M}\n\n{tabela(linhas)}")
    sys.exit(0 if all(passou for _, _, passou, _ in linhas) else 1)


if __name__ == "__main__":
    main()
