# Campanha final de testes

Checklist de aprovação de cada função do sistema (S9.3). Preencha **Resultado** com "Aprovado", "Reprovado" ou "Não testado" e anote a evidência. Um teste feito com o simulador não vale como teste com as placas: registre como "Simulado".

**Data:** ____ **Commit:** ____ **Responsáveis:** ____

## Preparação

- [ ] Duas placas com antena e o firmware da `main`
- [ ] Teste de 2 horas encerrado
- [ ] `Get-Service mosquitto, MongoDB` mostra os serviços rodando
- [ ] Ponte e dashboard abertos, com a ponte indicando o banco certo ("MongoDB Atlas estacao" ou "MongoDB estacao")
- [ ] `python -m unittest` termina com OK

## Funções

| # | Função | Como testar | Aprovado se | Resultado | Evidência |
|---|---|---|---|---|---|
| 1 | Telemetria | Deixar transmitindo por 5 min | Pacotes a cada 2 s, com RSSI e SNR | | |
| 2 | CRC e descarte | Conferir os contadores `invalidos` e `estranhos` | Pacotes inválidos ou de outros aparelhos não entram no banco | | |
| 3 | MQTT | Assinar `cubesat/#` e `groundstation/#` | Chegam mensagens em dado bruto, decodificado, enlace e status | | |
| 4 | Banco | Comparar um documento com o `raw` dele | Tensão, corrente, temperatura e contador iguais | | |
| 5 | API | Abrir `/api/telemetria/ultima` e `/api/estatisticas` | JSON válido e igual ao dashboard | | |
| 6 | Dashboard | Observar por 2 min | Atualiza sozinho; filtros e estatísticas funcionam | | |
| 7 | Solicitar telemetria | Botão no dashboard | Confirmado, e chega um pacote | | |
| 8 | Desativar e ativar envio | Botões no dashboard | Os pacotes param e voltam | | |
| 9 | Alterar intervalo | Mudar para 5 s | Pacotes a cada 5 s | | |
| 10 | Reiniciar sistema simulado | Botão no dashboard | O contador volta a 0, e o intervalo, a 2 s | | |
| 11 | Comando sem resposta | Desligar o CubeSat e enviar um comando | "Sem resposta" em cerca de 10 s | | |
| 12 | Cabo da estação solto | Desconectar e reconectar a USB | A ponte reconecta sozinha | | |
| 13 | Queda da internet | Desligar o Wi-Fi por 1 min, só com o Atlas | A ponte avisa, guarda os pacotes e grava todos depois | | |
| 14 | Identificação do receptor | Ligar cada receptor com o próprio `RECEPTOR_ID` | Cada um aparece separado nas estatísticas | | |
| 15 | Diversidade de antenas | Dois receptores, na mesma frequência, com antenas diferentes | Sem duplicar pacotes; mostra RSSI por receptor e o ganho | | |
| 16 | Diversidade de frequência | Ver as opções no [plano pós-MVP](plano-pos-mvp.md) | Pacotes registrados com a frequência usada | | |

## Conclusão

**Aprovadas:** __ de 16 **Reprovadas:** __ **Não testadas:** __

Pendências e decisão da equipe:
