import sys
from datetime import date
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from previsao import prever, somar_dias_uteis, dias_uteis_entre  # noqa: E402
from simulacao import gerar_carteira, simular_real  # noqa: E402
from avaliar import avaliar_rodada, placar  # noqa: E402

SEXTA = date(2026, 9, 4)  # segunda 07/09 é feriado


def pedidos(*linhas):
    return pd.DataFrame(linhas, columns=["pedido", "sku", "data_pedido", "quantidade"])


def test_dias_uteis_pulam_fim_de_semana_e_feriado():
    assert somar_dias_uteis(SEXTA, 1) == date(2026, 9, 8)
    assert dias_uteis_entre(SEXTA, date(2026, 9, 8)) == 1
    assert dias_uteis_entre(date(2026, 9, 8), SEXTA) == -1


def test_estoque_atende_primeiro_da_fila_hoje():
    p = pedidos([1, "A", date(2026, 9, 1), 50], [2, "A", date(2026, 9, 2), 50])
    r = prever(p, {"A": 60}, {"A": 10}, SEXTA).set_index("pedido")
    assert r.loc[1, "fonte"] == "ESTOQUE" and r.loc[1, "data_prevista"] == SEXTA
    # pedido 2: faltam 40 depois do estoque; 10/dia útil = 4 d.u. (08, 09, 10, 11)
    assert r.loc[2, "dias_uteis"] == 4 and r.loc[2, "data_prevista"] == date(2026, 9, 11)


def test_ordem_de_chegada_manda_nao_a_ordem_da_tabela():
    p = pedidos([2, "A", date(2026, 9, 2), 50], [1, "A", date(2026, 9, 1), 50])
    r = prever(p, {"A": 50}, {"A": 50}, SEXTA).set_index("pedido")
    assert r.loc[1, "fonte"] == "ESTOQUE" and r.loc[2, "fonte"] == "PRODUCAO"


def test_sem_producao_nao_inventa_data():
    r = prever(pedidos([1, "A", SEXTA, 10]), {}, {}, SEXTA)
    assert r.loc[0, "data_prevista"] is None


def test_entrada_invalida_e_barrada():
    with pytest.raises(ValueError, match="positiva"):
        prever(pedidos([1, "A", SEXTA, 0]), {}, {"A": 1}, SEXTA)


def test_sem_ruido_a_previsao_acerta_tudo():
    """Se a produção real for exatamente a média, o modelo tem de acertar 100%."""
    hoje = date(2026, 9, 14)
    p, est, prod = gerar_carteira(3, hoje)
    prev = prever(p, est, prod, hoje)
    real = simular_real(prev, est, prod, hoje, seed=3, ruido=0, prob_parada=0)
    assert (prev.data_prevista.values == real.values).all()


def test_modelo_ganha_da_promessa_padrao():
    df = pd.concat([avaliar_rodada(s) for s in range(10)])
    pl = placar(df).set_index("metodo")
    modelo, base = pl.iloc[0], pl.iloc[-1]
    assert modelo["acerto_mais_menos_1du_%"] > base["acerto_mais_menos_1du_%"]
    assert modelo["erro_medio_abs_du"] < base["erro_medio_abs_du"]


def test_ritmo_conservador_promete_menos_cedo():
    df = pd.concat([avaliar_rodada(s) for s in range(10)])
    pl = placar(df).set_index("metodo")
    assert pl.iloc[1]["prometeu_cedo_demais_%"] < pl.iloc[0]["prometeu_cedo_demais_%"]


def test_fator_ritmo_fora_da_faixa():
    with pytest.raises(ValueError, match="fator_ritmo"):
        prever(pedidos([1, "A", SEXTA, 10]), {}, {"A": 1}, SEXTA, fator_ritmo=1.2)
