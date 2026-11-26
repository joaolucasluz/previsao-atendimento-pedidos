"""Previsão de atendimento de pedidos pela fila de cada produto.

Regra (uma fila por SKU, ordem de chegada):
  1. o estoque LIVRE (não reservado) atende os primeiros da fila hoje;
  2. o que sobra espera a produção, que entra a um ritmo médio por dia útil;
  3. o pedido fica pronto no dia útil em que a soma (estoque + produção acumulada)
     cobre tudo o que está na frente dele mais ele mesmo.

Pedido parcial não é atendido: a data prevista é a do último item.
"""
from __future__ import annotations

import math
from datetime import date

import pandas as pd

from .calendario import FERIADOS_2026, somar_dias_uteis


def prever(pedidos: pd.DataFrame, estoque_livre: dict[str, float], producao_dia: dict[str, float],
           hoje: date, feriados: set[date] = FERIADOS_2026, fator_ritmo: float = 1.0) -> pd.DataFrame:
    """pedidos: colunas pedido, sku, data_pedido (date), quantidade.
    fator_ritmo < 1 planeja com produção abaixo da média (ex.: 0.85 = 85%),
    trocando um pouco de precisão por menos promessas cedo demais.
    Devolve os pedidos com data_prevista, dias_uteis e fonte (ESTOQUE ou PRODUCAO)."""
    obrig = {"pedido", "sku", "data_pedido", "quantidade"}
    if faltam := obrig - set(pedidos.columns):
        raise ValueError(f"colunas faltando: {sorted(faltam)}")
    if (pedidos.quantidade <= 0).any():
        raise ValueError("quantidade precisa ser positiva")
    if not 0 < fator_ritmo <= 1:
        raise ValueError("fator_ritmo deve estar entre 0 (exclusivo) e 1")

    df = pedidos.sort_values(["sku", "data_pedido", "pedido"]).copy()
    df["acumulado"] = df.groupby("sku").quantidade.cumsum()
    df["estoque_livre"] = df.sku.map(estoque_livre).fillna(0)
    df["producao_dia"] = df.sku.map(producao_dia).fillna(0) * fator_ritmo

    faltante = (df.acumulado - df.estoque_livre).clip(lower=0)

    def dias(falta: float, ritmo: float) -> float:
        if falta == 0:
            return 0
        if ritmo <= 0:
            return math.inf  # sem produção prevista: não há data honesta para dar
        return math.ceil(falta / ritmo - 1e-9)

    df["dias_uteis"] = [dias(f, r) for f, r in zip(faltante, df.producao_dia)]
    df["fonte"] = ["ESTOQUE" if d == 0 else "PRODUCAO" for d in df.dias_uteis]
    df["data_prevista"] = [None if math.isinf(d) else somar_dias_uteis(hoje, int(d), feriados)
                           for d in df.dias_uteis]
    return df.drop(columns=["acumulado", "estoque_livre", "producao_dia"]).reset_index(drop=True)
