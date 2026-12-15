# Campanha final de testes

Checklist de aprovação de cada função do sistema (S9.3). Preencha **Resultado** com "Aprovado", "Reprovado" ou "Não testado" e anote a evidência. Um teste feito com o simulador não vale como teste com as placas: registre como "Simulado".

**Data:** 15/12/2026 **Commit:** `b0b494a` **Responsáveis:** ____

## Preparação

- [ ] Duas placas com antena e o firmware da `main`
- [ ] Teste de 2 horas encerrado
- [ ] `Get-Service mosquitto, MongoDB` mostra os serviços rodando
- [ ] Ponte e dashboard abertos, com a ponte indicando o banco certo ("MongoDB Atlas estacao" ou "MongoDB estacao")
- [ ] `python -m unittest` termina com OK

## Funções

As funções 1 a 6 foram testadas durante o teste de 2 horas, só com observação. As outras mexem nas placas ou interrompem os pacotes, então ficam para depois dele.

As funções 7 a 10 podem ser testadas de uma vez, com a ponte e o dashboard rodando. O programa envia os comandos, confere os pacotes e escreve as linhas da tabela em cerca de 2 minutos:

```bash
venv\Scripts\python server\verificar_comandos.py
```

Para a função 11, desligue o CubeSat e acrescente `--sem-cubesat`. Se um pacote se perder bem na hora da função 7, repita o teste.

| # | Função | Como testar | Aprovado se | Resultado | Evidência |
|---|---|---|---|---|---|
| 1 | Telemetria | Deixar transmitindo por 5 min | Pacotes a cada 2 s, com RSSI e SNR | Aprovado | 16:03 às 16:36: 929 de 930 pacotes, no máximo 4 s entre dois; RSSI -35 dBm, SNR 9,6 dB |
| 2 | CRC e descarte | Conferir os contadores `invalidos` e `estranhos` | Pacotes inválidos ou de outros aparelhos não entram no banco | Aprovado | 30 pacotes de outro aparelho ignorados e nenhum inválido no período. Um pacote real com um bit trocado foi recusado pelo decodificador do servidor, nas 128 posições possíveis; nas placas, o descarte foi visto nos testes de novembro |
| 3 | MQTT | Assinar `cubesat/#` e `groundstation/#` | Chegam mensagens em dado bruto, decodificado, enlace e status | Aprovado | 60 s de escuta: 28 de 28 pacotes nos três tópicos de dados, e o status "online" |
| 4 | Banco | Comparar um documento com o `raw` dele | Tensão, corrente, temperatura e contador iguais | Aprovado | Os 929 pacotes gravados no Atlas conferem com o próprio `raw` |
| 5 | API | Abrir `/api/telemetria/ultima` e `/api/estatisticas` | JSON válido e igual ao dashboard | Aprovado | Respostas em JSON; filtros por receptor e frequência corretos; mesmos números do dashboard |
| 6 | Dashboard | Observar por 2 min | Atualiza sozinho; filtros e estatísticas funcionam | Aprovado | Observado por 2 min: atualizou sozinho, sem erros no navegador; filtro por receptor e estatísticas por hora funcionam |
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
