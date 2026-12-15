# Comparação de antena e frequência com um receptor

Roteiro da versão reduzida da diversidade (S7.2, S7.3 e S7.5), para quem tem só dois conjuntos de LION, ESP32 e antena. O mesmo receptor é testado em uma configuração de cada vez.

**O que isso mostra:** quanto o RSSI, o SNR e a recepção mudam com a antena e com a frequência.
**O que não mostra:** o ganho de diversidade, que exige dois ou mais receptores ouvindo a mesma transmissão. Essa parte só foi testada com o simulador.

## Montagem

- Deixe as placas a pelo menos 2 m uma da outra, de preferência mais. Lado a lado, o sinal é tão forte que esconde a diferença entre as configurações.
- Para afastar o CubeSat, ligue-o em um carregador ou power bank USB.
- Marque com fita a posição das placas e das antenas. Só o que está sendo testado pode mudar.
- Ninguém passa entre as placas durante a medida.
- **Nunca ligue o CubeSat sem antena.** Troque a antena ou mexa no conector sempre com a placa sem energia.

## Configurações

Cada uma tem o próprio `RECEPTOR_ID`, para ficar identificada no banco. Meça por 5 minutos, cerca de 150 pacotes.

| Ordem | `RECEPTOR_ID` | Antena da estação | Frequência | O que gravar |
|---|---|---|---|---|
| 1 | 1 | Vertical | 915 MHz | Estação |
| 2 | 2 | Horizontal, ou outro modelo de antena | 915 MHz | Estação |
| 3 | 1 | Vertical, de novo | 915 MHz | Estação |
| 4 | 3 | Vertical | 923,3 MHz | Estação **e** CubeSat |

A etapa 3 repete a primeira. Se as duas derem RSSI parecido, a diferença da etapa 2 vem da antena, e não do ambiente. Compare a frequência (etapa 4) com a etapa 3.

A posição da antena muda a polarização do sinal recebido. Ela substitui a segunda antena quando só há duas.

Entre as etapas 3 e 4, dá para fazer o [teste de alcance](roteiro-alcance.md), um extra que usa a mesma configuração da etapa 3.

Os comandos de gravação estão no [README](../README.md#como-operar-mais-de-um-receptor). Encerre a ponte antes de gravar a estação e abra-a de novo depois. No fim, volte as duas placas para 915 MHz.

## Resultado

```bash
python server/comparar_configuracoes.py --desde "2026-12-15 18:30" --nome "1=Antena vertical" --nome "2=Antena horizontal" --nome "3=Antena vertical, 923,3 MHz"
```

O comparador descarta os 10 segundos das pontas de cada bloco, quando alguém ainda pode estar mexendo na placa.
