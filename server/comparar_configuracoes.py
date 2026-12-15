"""Compara RSSI, SNR e recepção entre configurações testadas uma de cada vez (S7.5).

Cada bloco contínuo com o mesmo receptor e frequência vira uma linha, em ordem de tempo. Repetir
a primeira configuração no meio do ensaio mostra quanto o ambiente mudou sozinho.

    python server/comparar_configuracoes.py --desde "2026-12-15 18:30" \
        --nome "1=Antena na vertical" --nome "2=Antena na horizontal" --saida docs/comparacao.md

Não calcula ganho de diversidade: isso exige receptores ouvindo a mesma transmissão.
"""
import argparse
import os
import sys
from datetime import datetime
from statistics import mean, stdev

from relatorio_testes import (
    BANCO_PADRAO, FORMATO_BANCO, banco_para_local, decimal, ler_dados, local_para_banco, medir_periodo, porcentagem,
    texto_duracao,
)
from metricas import calcular_enlace

PAUSA_ENTRE_BLOCOS_S = 60
MARGEM_S = 10  # descartada em cada ponta: alguém ainda pode estar mexendo na placa
MINIMO_PACOTES = 30


def _momento(pacote):
    return datetime.strptime(pacote["data_hora"], FORMATO_BANCO)


def _origem(pacote):
    return pacote.get("receptor_id"), pacote.get("frequencia_mhz")


def separar_blocos(pacotes, margem_s=MARGEM_S):
    """Divide quando muda o receptor ou a frequência, ou quando há uma pausa longa."""
    blocos = []
    for pacote in pacotes:
        anterior = blocos[-1][-1] if blocos else None
        if (anterior is None or _origem(anterior) != _origem(pacote)
                or (_momento(pacote) - _momento(anterior)).total_seconds() > PAUSA_ENTRE_BLOCOS_S):
            blocos.append([])
        blocos[-1].append(pacote)
    aparados = []
    for bloco in blocos:
        inicio, fim = _momento(bloco[0]), _momento(bloco[-1])
        aparados.append([p for p in bloco if (_momento(p) - inicio).total_seconds() >= margem_s
                         and (fim - _momento(p)).total_seconds() >= margem_s])
    return [bloco for bloco in aparados if len(bloco) >= MINIMO_PACOTES]


def _media_desvio(pacotes, campo, casas):
    valores = [p[campo] for p in pacotes if p.get(campo) is not None]
    if len(valores) < 2:
        return "–"
    return f"{decimal(mean(valores), casas)} ± {decimal(stdev(valores), casas)}"


def gerar_comparacao(pacotes, nomes=None):
    blocos = separar_blocos(pacotes)
    if not blocos:
        return f"# Comparação entre configurações\n\nNenhum bloco com pelo menos {MINIMO_PACOTES} pacotes.\n"
    nomes = nomes or {}
    referencia = mean(p["rssi"] for p in blocos[0])
    linhas = [
        "# Comparação entre configurações", "",
        "Configurações medidas uma de cada vez. A diferença de RSSI é em relação à primeira linha.", "",
        "| # | Início | Duração | Receptor | Configuração | Frequência (MHz) | Recebidos | Recepção "
        "| RSSI (dBm) | Diferença (dB) | SNR (dB) |",
        "|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for numero, bloco in enumerate(blocos, start=1):
        receptor, frequencia = _origem(bloco[0])
        enlace = calcular_enlace(bloco)
        diferenca = mean(p["rssi"] for p in bloco) - referencia
        linhas.append(
            f"| {numero} | {banco_para_local(bloco[0]['data_hora'])[-8:]} | {texto_duracao(medir_periodo(bloco)[0])} "
            f"| {receptor} | {nomes.get(str(receptor), '–')} | {decimal(frequencia)} "
            f"| {enlace['recebidos']} de {enlace['esperados']} | {porcentagem(enlace['taxa_recepcao'])} "
            f"| {_media_desvio(bloco, 'rssi', 1)} | {'–' if numero == 1 else f'{diferenca:+.1f}'.replace('.', ',')} "
            f"| {_media_desvio(bloco, 'snr', 1)} |")
    return "\n".join(linhas) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--banco", default=BANCO_PADRAO)
    parser.add_argument("--desde", required=True, help='horário local de início, como "2026-12-15 18:30"')
    parser.add_argument("--nome", action="append", default=[], metavar="ID=DESCRIÇÃO",
                        help="descreve a configuração de um RECEPTOR_ID; pode repetir")
    parser.add_argument("--saida", help="grava em um arquivo, em vez de mostrar na tela")
    args = parser.parse_args()
    nomes = dict(item.split("=", 1) for item in args.nome)
    texto = gerar_comparacao(ler_dados(os.path.abspath(args.banco), local_para_banco(args.desde))[0], nomes)
    if args.saida:
        with open(args.saida, "w", encoding="utf-8") as arquivo:
            arquivo.write(texto)
        print(f"Comparação gravada em {args.saida}")
    else:
        sys.stdout.reconfigure(encoding="utf-8")
        print(texto)


if __name__ == "__main__":
    main()
