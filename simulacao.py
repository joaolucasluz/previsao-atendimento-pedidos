"""Gera uma carteira FICTÍCIA de pedidos e simula o que "aconteceu de verdade".

A produção real varia dia a dia em torno da média (e às vezes para, por manutenção).
Assim dá para medir a previsão contra um resultado que ela não conhecia.
"""
from __future__ import annotations

import random
from datetime import date, timedelta

import pandas as pd

from previsao.calendario import FERIADOS_2026, somar_dias_uteis


def gerar_carteira(seed: int, hoje: date, n_skus: int = 25):
    rnd = random.Random(seed)
    skus = [f"SKU-{i:03d}" for i in range(1, n_skus + 1)]
    producao = {s: rnd.choice([40, 60, 80, 120, 200]) for s in skus}
    estoque = {s: rnd.choice([0, 0, 50, 150, 400]) for s in skus}
    linhas, pid = [], 1
    for s in skus:
        for _ in range(rnd.randint(3, 12)):
            linhas.append({"pedido": pid, "sku": s,
                           "data_pedido": hoje - timedelta(days=rnd.randint(0, 20)),
                           "quantidade": rnd.choice([20, 40, 60, 100, 150, 300])})
            pid += 1
    return pd.DataFrame(linhas), estoque, producao


def simular_real(pedidos: pd.DataFrame, estoque: dict, producao: dict, hoje: date, seed: int,
                 ruido: float = 0.35, prob_parada: float = 0.06, horizonte: int = 200,
                 feriados: set[date] = FERIADOS_2026) -> pd.Series:
    """Data em que cada pedido foi realmente atendido, com produção diária aleatória."""
    rnd = random.Random(seed + 1000)
    real = {}
    for sku, fila in pedidos.sort_values(["data_pedido", "pedido"]).groupby("sku"):
        disponivel, dia, k = estoque.get(sku, 0), hoje, 0
        for _, p in fila.iterrows():
            while disponivel < p.quantidade and k < horizonte:
                k += 1
                dia = somar_dias_uteis(hoje, k, feriados)
                parou = rnd.random() < prob_parada
                fator = 0 if parou else max(0.0, rnd.gauss(1, ruido))
                disponivel += producao.get(sku, 0) * fator
            real[p.pedido] = dia if disponivel >= p.quantidade else None
            disponivel -= p.quantidade
    return pedidos.pedido.map(real)
