"""Mede a previsão contra o que "aconteceu" e contra a promessa padrão do comercial.

Baseline = o que costuma ser prometido sem olhar a fila: data do pedido + 5 dias úteis.
Uso:  python avaliar.py [--rodadas 30]
"""
from __future__ import annotations

import argparse
from datetime import date

import pandas as pd

from previsao import prever, somar_dias_uteis, dias_uteis_entre
from simulacao import gerar_carteira, simular_real

HOJE = date(2026, 9, 14)
PRAZO_PADRAO = 5


def avaliar_rodada(seed: int, hoje: date = HOJE, fator_conservador: float = 0.85) -> pd.DataFrame:
    pedidos, estoque, producao = gerar_carteira(seed, hoje)
    prev = prever(pedidos, estoque, producao, hoje)
    prev["data_conservadora"] = prever(pedidos, estoque, producao, hoje,
                                       fator_ritmo=fator_conservador).data_prevista.values
    prev["data_real"] = simular_real(prev, estoque, producao, hoje, seed).values
    prev["data_baseline"] = [max(somar_dias_uteis(d, PRAZO_PADRAO), hoje) for d in prev.data_pedido]
    prev = prev.dropna(subset=["data_real", "data_prevista"])
    prev["erro_modelo"] = [dias_uteis_entre(r, p) for r, p in zip(prev.data_real, prev.data_prevista)]
    prev["erro_conservador"] = [dias_uteis_entre(r, c) for r, c in zip(prev.data_real, prev.data_conservadora)]
    prev["erro_baseline"] = [dias_uteis_entre(r, b) for r, b in zip(prev.data_real, prev.data_baseline)]
    return prev


def placar(df: pd.DataFrame) -> pd.DataFrame:
    linhas = []
    for nome, col in [("Fila por SKU (este projeto)", "erro_modelo"),
                      ("Fila por SKU, ritmo a 85%", "erro_conservador"),
                      ("Promessa padrão: pedido + 5 d.u.", "erro_baseline")]:
        e = df[col]
        linhas.append({
            "metodo": nome,
            "pedidos": len(e),
            "acerto_mais_menos_1du_%": round(100 * (e.abs() <= 1).mean(), 1),
            "erro_medio_abs_du": round(e.abs().mean(), 2),
            "prometeu_cedo_demais_%": round(100 * (e < -1).mean(), 1),
        })
    return pd.DataFrame(linhas)


def main(rodadas: int) -> None:
    todas = pd.concat([avaliar_rodada(s) for s in range(rodadas)], ignore_index=True)
    print(f"{rodadas} carteiras simuladas, {len(todas)} pedidos\n")
    print(placar(todas).to_string(index=False))
    print("\nPor origem do atendimento (modelo):")
    print(todas.groupby("fonte").erro_modelo.agg(
        pedidos="count", acerto=lambda e: round(100 * (e.abs() <= 1).mean(), 1)).to_string())


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--rodadas", type=int, default=30)
    main(ap.parse_args().rodadas)
