# Demonstração final

Roteiro de cerca de 15 minutos para mostrar o sistema completo (S9.5). Use a preparação e a tabela de problemas da [demonstração do MVP](demo-mvp.md).

## Antes

- [ ] [Campanha final](campanha-final.md) preenchida: não demonstre o que não foi aprovado
- [ ] Internet testada no local da apresentação
- [ ] Para usar o Atlas, IP da rede liberado em *Network Access*. Sem isso, use o banco local: `$env:ESTACAO_MONGO_URI = "mongodb://127.0.0.1:27017"` nos terminais da ponte e do dashboard
- [ ] Data Explorer do Atlas já aberto na coleção `pacotes`, sem mostrar senhas nem o arquivo `.env`
- [ ] [Relatório de testes](relatorio-testes.md) aberto

## Roteiro

| Tempo | Mostrar | O que dizer |
|---|---|---|
| 1 min | As placas e o fluxo do sistema | "O CubeSat simulado transmite por LoRa; a estação valida e entrega ao servidor, que publica, grava e mostra." |
| 3 min | **Coleta:** dashboard recebendo pacotes | "Cada pacote traz telemetria, RSSI e SNR. O CRC descarta o que chega corrompido." |
| 2 min | **Armazenamento:** o mesmo pacote no Atlas | "Este contador que apareceu no dashboard já está no banco, com a hora da recepção." |
| 3 min | **Comandos:** mudar o intervalo para 5 s, depois reiniciar | "O comando vai pelo rádio, e o CubeSat confirma. O dashboard mostra a confirmação e o novo ritmo." |
| 2 min | **Estatísticas:** tabela por receptor e por hora | "A perda é estimada pelos contadores que faltam, separando o corrompido do que não chegou." |
| 2 min | **Diversidade** | Ver abaixo |
| 2 min | Relatório: ensaio de 1 hora, teste de 2 horas e limitações | Apresente os números medidos e diga o que não foi testado. |

## Diversidade

- **Com dois ou mais receptores:** mostre o bloco "Ganho de diversidade" e cubra a antena de um deles. O conjunto continua recebendo.
- **Com um receptor só:** rode `python simular.py --receptores 3` depois de encerrar o dashboard das placas, e **avise que os dados são simulados**. Mostre também a comparação feita com as placas, se houver.

## Se a internet cair

A ponte continua lendo as placas e guarda os pacotes, mas o dashboard para de atualizar, porque também lê do Atlas. Continue pelo relatório ou reinicie a ponte e o dashboard com o banco local.
