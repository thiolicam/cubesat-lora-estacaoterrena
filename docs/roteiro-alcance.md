# Teste de alcance

Roteiro para medir RSSI, SNR e recepção em várias distâncias. É um teste extra, fora das 54 atividades do cronograma. Leva cerca de 40 minutos.

## Quando fazer

Depois da etapa 3 da [comparação de antenas](comparacao-receptores.md) e antes da etapa 4. Nesse momento, as duas placas já estão em 915 MHz, com a antena vertical, e nada precisa ser regravado.

## Material

- [ ] Power bank ou carregador USB para o CubeSat. Alguns power banks desligam sozinhos com aparelhos que gastam pouco: ligue o CubeSat nele por 5 minutos antes e veja se os pacotes continuam
- [ ] Trena para os primeiros pontos e mapa no celular para os mais distantes
- [ ] Caixa ou suporte para manter o CubeSat sempre na mesma altura, a cerca de 1 m do chão
- [ ] Notebook na tomada, com a ponte e o dashboard abertos

**Nunca ligue o CubeSat sem antena**, e não mexa no conector com ele ligado.

## Como medir

1. Deixe a estação parada, com a antena na vertical. Ela não sai do lugar até o fim.
2. Leve o CubeSat até o ponto, apoie-o no suporte com a antena na vertical e afaste-se.
3. Espere 15 segundos, anote a hora de início e conte 5 minutos. Fique fora da linha entre as placas.
4. Anote a hora de fim **antes** de mexer no CubeSat e siga para o próximo ponto.

Use o relógio do notebook, ou confira se o do celular marca a mesma hora. Com duas pessoas, uma leva o CubeSat e a outra acompanha o dashboard e anota.

| Ponto | Distância (m) | Local | Há visada direta? | Início | Fim |
|---|---|---|---|---|---|
| 1 | 2 | | | | |
| 2 | 10 | | | | |
| 3 | 30 | | | | |
| 4 | 100 | | | | |
| 5 | ___ | Outro cômodo, com parede | Não | | |
| 6 | 2, de novo | | | | |

As distâncias são sugestões: use as que couberem no local e anote a medida real. O ponto 6 repete o primeiro e mostra se algo mudou durante o teste.

**Se os pacotes pararem em um ponto:** complete os 5 minutos e confira se o LED do CubeSat ou do power bank ainda está aceso. Se estiver, o ponto vale como 0%. Se não estiver, descarte-o, porque a falha foi de energia.

## Resultado

Troque as distâncias e os horários pelos anotados. Separe os pontos com visada direta dos que têm parede, porque a comparação com a teoria só vale para os primeiros:

```bash
python server/analisar_alcance.py --data 2026-12-15 --ponto "2=18:50-18:55" --ponto "10=18:57-19:02" --ponto "30=19:04-19:09" --ponto "100=19:12-19:17" --ponto "2=19:20-19:25;Repetição" --saida docs/teste-alcance.md
```

O relatório traz uma tabela e um gráfico do RSSI medido ao lado do esperado no espaço livre, que cai 20 dB a cada vez que a distância fica 10 vezes maior.

## O que o resultado vale

- Vale para este local, estas antenas e esta altura. Paredes, chão e pessoas mudam o sinal.
- Não é o alcance máximo, a menos que os pacotes tenham parado de chegar em algum ponto.
- Não representa um satélite em órbita, que fica a centenas de quilômetros e com visada direta.
