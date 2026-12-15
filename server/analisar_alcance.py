"""RSSI, SNR e recepção em cada distância do teste de alcance, com a comparação com a teoria.

Informe cada ponto com a distância em metros e o horário local em que o CubeSat ficou parado nele:

    python server/analisar_alcance.py --data 2026-12-15 --ponto "2=18:50-18:55" \
        --ponto "10=18:57-19:02" --ponto "30=19:05-19:10:30;Corredor" --saida docs/teste-alcance.md

A recepção é calculada pelo tempo no ponto, e não só pelos contadores: assim, um ponto onde nada
chegou aparece como 0%, em vez de sumir da tabela.
"""
import argparse
import os
import sys
from datetime import datetime
from math import log10
from statistics import mean, stdev

from relatorio_testes import (
    BANCO_PADRAO, FORMATO_BANCO, banco_para_local, decimal, ler_dados, local_para_banco, porcentagem,
)

PERDA_ESPACO_LIVRE = 20  # dB a cada vez que a distância fica 10 vezes maior
SALTO_MAXIMO = 10        # acima disso, o CubeSat pode ter sido religado entre os dois pacotes


def ler_ponto(texto, data):
    """Converte "30=19:05-19:10;Corredor" em distância, início e fim (no horário do banco) e nome."""
    distancia, resto = texto.split("=", 1)
    horario, _, nome = resto.partition(";")
    inicio, fim = (local_para_banco(f"{data} {parte.strip()}") for parte in horario.split("-"))
    metros = float(distancia.replace(",", "."))
    if metros <= 0 or fim <= inicio:
        raise ValueError(f"Ponto inválido: {texto}")
    return {"metros": metros, "inicio": inicio, "fim": fim, "nome": nome.strip()}


def _momento(texto):
    return datetime.strptime(texto, FORMATO_BANCO)


def medir_intervalo(pacotes):
    """Segundos entre duas transmissões, medidos pelos contadores de todo o teste."""
    segundos = transmissoes = 0
    for anterior, atual in zip(pacotes, pacotes[1:]):
        salto = atual["contador"] - anterior["contador"]
        if 0 < salto <= SALTO_MAXIMO:
            segundos += (_momento(atual["data_hora"]) - _momento(anterior["data_hora"])).total_seconds()
            transmissoes += salto
    return segundos / transmissoes if segundos else None


def _media_desvio(pacotes, campo):
    valores = [p[campo] for p in pacotes if p.get(campo) is not None]
    return (mean(valores) if valores else None), (stdev(valores) if len(valores) > 1 else None)


def analisar(pacotes, pontos):
    intervalo = medir_intervalo(pacotes)
    if intervalo is None:
        return []
    resultados = []
    for ponto in sorted(pontos, key=lambda p: p["inicio"]):
        recebidos = [p for p in pacotes if ponto["inicio"] <= p["data_hora"] <= ponto["fim"]]
        segundos = (_momento(ponto["fim"]) - _momento(ponto["inicio"])).total_seconds()
        esperados = max(round(segundos / intervalo), len(recebidos))
        rssi, desvio_rssi = _media_desvio(recebidos, "rssi")
        snr, desvio_snr = _media_desvio(recebidos, "snr")
        resultados.append({**ponto, "recebidos": len(recebidos), "esperados": esperados,
                           "taxa": len(recebidos) / esperados, "rssi": rssi, "desvio_rssi": desvio_rssi,
                           "snr": snr, "desvio_snr": desvio_snr})
    com_sinal = [r for r in resultados if r["rssi"] is not None]
    if com_sinal:
        menor = min(r["metros"] for r in com_sinal)
        referencia = mean(r["rssi"] for r in com_sinal if r["metros"] == menor)
        for r in resultados:
            r["teoria"] = referencia - PERDA_ESPACO_LIVRE * log10(r["metros"] / menor)
    return resultados


def expoente_de_perda(resultados):
    """Inclinação do RSSI com a distância: 2 no espaço livre, maior com paredes e obstáculos."""
    pontos = [(log10(r["metros"]), r["rssi"]) for r in resultados if r["rssi"] is not None]
    if len({x for x, _ in pontos}) < 3:
        return None
    mx, my = mean(x for x, _ in pontos), mean(y for _, y in pontos)
    inclinacao = sum((x - mx) * (y - my) for x, y in pontos) / sum((x - mx) ** 2 for x, _ in pontos)
    return -inclinacao / 10


def _com_desvio(media, desvio):
    return decimal(media) if desvio is None else f"{decimal(media)} ± {decimal(desvio)}"


def gerar_relatorio(resultados, grafico=None):
    if not any(r["recebidos"] for r in resultados):
        return "# Teste de alcance\n\nNenhum pacote recebido nos horários informados.\n"
    linhas = [
        "# Teste de alcance", "",
        "| Distância (m) | Local | Horário | Recebidos | Recepção | RSSI (dBm) | Espaço livre (dBm) | SNR (dB) |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in resultados:
        distancia = f"{r['metros']:g}".replace(".", ",")
        linhas.append(f"| {distancia} | {r['nome'] or '–'} "
                      f"| {banco_para_local(r['inicio'])[-8:]} a {banco_para_local(r['fim'])[-8:]} "
                      f"| {r['recebidos']} de {r['esperados']} | {porcentagem(r['taxa'])} "
                      f"| {_com_desvio(r['rssi'], r['desvio_rssi'])} | {decimal(r['teoria'])} "
                      f"| {_com_desvio(r['snr'], r['desvio_snr'])} |")
    linhas += ["", "**Espaço livre:** queda esperada sem obstáculos, a partir do RSSI medido no ponto mais próximo. "
               "Os pacotes esperados vêm do tempo em cada ponto e têm margem de um pacote."]
    expoente = expoente_de_perda(resultados)
    if expoente is not None:
        linhas += ["", f"**Expoente de perda medido:** {decimal(expoente)}. No espaço livre, seria 2,0."]
    if any(r["recebidos"] < r["esperados"] and r["rssi"] is not None for r in resultados):
        linhas += ["", "O RSSI médio só conta os pacotes que chegaram. Onde houve perda, "
                   "o sinal real era mais fraco do que o mostrado."]
    if grafico:
        linhas += ["", f"![RSSI medido e esperado em cada distância]({grafico})"]
    return "\n".join(linhas) + "\n"


def gerar_grafico(resultados):
    """SVG com o RSSI por distância, em escala logarítmica."""
    com_sinal = [r for r in resultados if r["rssi"] is not None]
    distancias = sorted({r["metros"] for r in resultados})
    if not com_sinal or len(distancias) < 2:
        return None
    valores = [r["rssi"] for r in com_sinal] + [r["teoria"] for r in resultados]
    topo, base = (int(max(valores)) // 10 + 1) * 10, (int(min(valores)) // 10 - 1) * 10
    minimo, maximo = log10(distancias[0]), log10(distancias[-1])

    def x(metros):
        return 90 + (log10(metros) - minimo) / (maximo - minimo) * 660

    def y(rssi):
        return 50 + (topo - rssi) / (topo - base) * 340

    partes = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 470" font-family="sans-serif" font-size="15">',
              '<rect width="800" height="470" fill="#ffffff"/>']
    for nivel in range(base, topo + 1, 10):
        partes.append(f'<path d="M90 {y(nivel):.0f}H750" stroke="#d5dbe0"/>'
                      f'<text x="80" y="{y(nivel) + 5:.0f}" text-anchor="end" fill="#4a515c">{nivel}</text>')
    for metros in distancias:
        rotulo = f"{metros:g} m".replace(".", ",")
        partes.append(f'<text x="{x(metros):.0f}" y="415" text-anchor="middle" fill="#4a515c">{rotulo}</text>')
    teoria = {r["metros"]: r["teoria"] for r in resultados}
    partes.append('<polyline fill="none" stroke="#6b7380" stroke-width="2" stroke-dasharray="7 6" points="'
                  + " ".join(f"{x(d):.1f},{y(teoria[d]):.1f}" for d in distancias) + '"/>')
    for r in com_sinal:
        partes.append(f'<circle cx="{x(r["metros"]):.1f}" cy="{y(r["rssi"]):.1f}" r="7" fill="#b23806"/>')
    partes.append('<text x="90" y="28" fill="#14171c">RSSI (dBm)</text>'
                  '<circle cx="290" cy="447" r="6" fill="#b23806"/><text x="304" y="452" fill="#14171c">Medido</text>'
                  '<path d="M400 447H440" stroke="#6b7380" stroke-width="2" stroke-dasharray="7 6"/>'
                  '<text x="450" y="452" fill="#14171c">Espaço livre</text></svg>')
    return "".join(partes)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--banco", default=BANCO_PADRAO)
    parser.add_argument("--data", required=True, help="dia do teste, como 2026-12-15")
    parser.add_argument("--ponto", action="append", required=True, metavar="METROS=INÍCIO-FIM[;LOCAL]",
                        help="distância e horário local; repita para cada ponto")
    parser.add_argument("--saida", help="grava o relatório e, ao lado, o gráfico em SVG")
    args = parser.parse_args()
    try:
        pontos = [ler_ponto(texto, args.data) for texto in args.ponto]
    except ValueError as erro:
        parser.error(str(erro))
    pacotes = ler_dados(os.path.abspath(args.banco), min(p["inicio"] for p in pontos))[0]
    resultados = analisar(pacotes, pontos)
    grafico = gerar_grafico(resultados) if args.saida else None
    nome_grafico = os.path.splitext(os.path.basename(args.saida))[0] + ".svg" if grafico else None
    texto = gerar_relatorio(resultados, nome_grafico)
    if not args.saida:
        sys.stdout.reconfigure(encoding="utf-8")
        print(texto)
        return
    with open(args.saida, "w", encoding="utf-8") as arquivo:
        arquivo.write(texto)
    if grafico:
        with open(os.path.join(os.path.dirname(args.saida), nome_grafico), "w", encoding="utf-8") as arquivo:
            arquivo.write(grafico)
    print(f"Relatório gravado em {args.saida}")


if __name__ == "__main__":
    main()
