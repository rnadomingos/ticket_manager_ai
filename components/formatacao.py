"""Formatação pt-BR compartilhada pelas páginas (Blueprint 16, seção 8)."""

from __future__ import annotations


def numero(value: float | int | None) -> str:
    """Inteiro com separador de milhar pt-BR (ex.: 15.083)."""
    if value is None:
        return "Indisponível"
    return f"{int(round(value)):,}".replace(",", ".")


def decimal(value: float | int | None, casas: int = 1) -> str:
    """Decimal com vírgula e milhar pt-BR (ex.: 1.234,5)."""
    if value is None:
        return "Indisponível"
    texto = f"{value:,.{casas}f}"
    return texto.replace(",", "§").replace(".", ",").replace("§", ".")


def percentual(value: float | None, casas: int = 1) -> str:
    """Percentual pt-BR (ex.: 87,5%); None vira 'Indisponível'."""
    if value is None:
        return "Indisponível"
    return f"{decimal(value, casas)}%"


def dias(value: float | int | None, casas: int = 1) -> str:
    """Duração em dias pt-BR (ex.: 12,5 dias)."""
    if value is None:
        return "Indisponível"
    return f"{decimal(value, casas)} dias"
