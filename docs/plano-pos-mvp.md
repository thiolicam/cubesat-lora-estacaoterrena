# Plano pós-MVP

Atividades que faltam para encerrar o projeto (S5.6). Revisto em 15/12/2026; a primeira versão é de 10/11/2026. As horas são as do cronograma original, que terminava em 6/9/2026.

## Situação

Das 54 atividades do cronograma, 43 estão concluídas, contando este plano. Faltam 11:

| Etapa | Atividades | Horas | Situação |
|---|---|---|---|
| 1. Estabilidade | S8.5 teste de 2 horas, S8.6 correções | 4 | Teste iniciado em 15/12, às 16:03, gravando no MongoDB Atlas |
| 2. Diversidade | S7.1 receptores, S7.2 antenas, S7.3 frequências, S7.5 comparação | 15 | Versão reduzida, com 2 conjuntos: [roteiro](comparacao-receptores.md) |
| 3. Campanha final | S9.3 | 5 | [Checklist](campanha-final.md) pronto para preencher |
| 4. Relatório e organização | S9.4 relatório, S9.6 revisão do repositório | 5 | Relatório de Iniciação Científica escrito, à espera dos resultados finais; testes em [relatorio-testes.md](relatorio-testes.md) |
| 5. Apresentações | S5.5 MVP, S9.5 demonstração final | 6 | Roteiros prontos: [MVP](demo-mvp.md) e [final](demo-final.md); falta apresentar |

## Diversidade: o que dá para fazer com cada quantidade de placas

**A equipe tem 2 conjuntos** (confirmado em 15/12/2026), então vale a primeira linha da tabela.

Um conjunto é uma LION, um ESP32 e uma antena. O CubeSat usa um, e cada receptor, outro.

| Conjuntos | O que é possível | Critério do cronograma |
|---|---|---|
| 2 | Comparar antenas e frequências uma de cada vez, com o mesmo receptor. Dá RSSI e SNR reais por configuração, mas não o ganho de diversidade, que exige recepção simultânea | Não atende S7.1, S7.2 e S7.3; S7.5 fica parcial |
| 3 | Dois receptores simultâneos: diversidade de antenas completa | Atende S7.2; S7.1 pede três receptores |
| 4 ou mais | Três receptores simultâneos | Atende S7.1 e S7.2 |

**Diversidade de frequência (S7.3):** o CubeSat tem um único RFM95, que transmite em uma frequência de cada vez. Para dois receptores em frequências diferentes ouvirem o mesmo pacote, é preciso um segundo transmissor ou mudar o firmware para repetir cada pacote nas duas frequências.

O que não puder ser feito com as placas disponíveis entra no relatório como limitação, e a orientação decide se aceita.

## Decisões pendentes

1. Se a orientação aceita a comparação reduzida no lugar de S7.1, S7.2 e S7.3.
2. Data da apresentação.
