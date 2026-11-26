# previsao-atendimento-pedidos

Dá uma data de atendimento para cada pedido olhando a fila do produto, em vez do prazo fixo de 5 dias úteis que o comercial costuma prometer.

A regra:

1. uma fila por SKU, em ordem de chegada;
2. o estoque livre atende os primeiros da fila hoje;
3. o resto espera a produção média diária, contando só dias úteis (fim de semana e feriado não produzem);
4. pedido parcial não conta: a data é a do último item;
5. SKU sem produção cadastrada fica sem data.

Exemplo, com estoque livre de 150 e produção de 60/dia:

```
pedido   qtd   acumulado   falta   dias úteis
#41      100      100          0       0  (sai do estoque)
#57      100      200         50       1
#63      150      350        200       4
```

## Funciona?

`avaliar.py` gera 30 carteiras fictícias e simula a produção real variando ±35% por dia, com 6% de chance de parada. A previsão não sabe dessa variação.

| | acerto em ±1 dia útil | erro médio | prometeu cedo demais |
|---|---:|---:|---:|
| fila por SKU | 81,8% | 0,81 d.u. | 16,7% |
| fila por SKU, ritmo a 85% | 78,4% | 0,90 d.u. | 3,7% |
| pedido + 5 d.u. | 26,9% | 5,86 d.u. | 69,9% |

Os 16,7% de promessa cedo demais me incomodaram, porque é a promessa furada que gera reclamação. Por isso existe o `fator_ritmo`: planejando com 85% da produção, quase some, e o acerto cai pouco. Qual usar é decisão de quem fala com o cliente.

```bash
pip install -r requirements.txt
python avaliar.py
python -m pytest -q
```

Um dos testes roda a simulação sem variação nenhuma e exige 100% de acerto. Se falhar, é bug na regra.

Ainda não trata prioridade de cliente, reserva de estoque nem capacidade de expedição.
