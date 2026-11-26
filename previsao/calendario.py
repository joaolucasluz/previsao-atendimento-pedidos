"""Dias úteis: sem sábado, domingo e feriados nacionais fixos."""
from __future__ import annotations

from datetime import date, timedelta

FERIADOS_2026 = {
    date(2026, 1, 1), date(2026, 2, 16), date(2026, 2, 17), date(2026, 4, 3), date(2026, 4, 21),
    date(2026, 5, 1), date(2026, 6, 4), date(2026, 9, 7), date(2026, 10, 12), date(2026, 11, 2),
    date(2026, 11, 15), date(2026, 11, 20), date(2026, 12, 25),
}


def eh_dia_util(d: date, feriados: set[date] = FERIADOS_2026) -> bool:
    return d.weekday() < 5 and d not in feriados


def somar_dias_uteis(inicio: date, n: int, feriados: set[date] = FERIADOS_2026) -> date:
    """Data do n-ésimo dia útil DEPOIS de `inicio` (n=0 devolve o próprio início)."""
    d = inicio
    while n > 0:
        d += timedelta(days=1)
        if eh_dia_util(d, feriados):
            n -= 1
    return d


def dias_uteis_entre(a: date, b: date, feriados: set[date] = FERIADOS_2026) -> int:
    """Dias úteis de a (exclusivo) até b (inclusivo). Negativo se b < a."""
    if b < a:
        return -dias_uteis_entre(b, a, feriados)
    return sum(eh_dia_util(a + timedelta(days=i), feriados) for i in range(1, (b - a).days + 1))
