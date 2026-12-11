"""Genera datos/catalogo_bcrp.csv a partir del catálogo de series que publica Datero.

Uso:
    uv run python scripts/actualizar_catalogo.py RUTA/bcrp_base.csv

El archivo de entrada es el `bcrp_base.csv` que genera el scraper de Datero. Este
script solo elige columnas, les pone nombres cortos y convierte las fechas de inicio
y fin a año-mes-día (primer día del periodo).
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

SALIDA = Path(__file__).resolve().parent.parent / "datos" / "catalogo_bcrp.csv"

COLUMNAS = {
    "codigo_serie": "codigo",
    "nombre_serie": "nombre",
    "grupo_serie": "grupo",
    "categoria": "categoria",
    "subcategoria": "subcategoria",
    "periodicidad": "periodicidad",
    "fecha_inicio": "inicio",
    "fecha_fin": "fin",
    "ultima_actualizacion": "actualizado",
}

MESES = {
    "ene": 1, "feb": 2, "mar": 3, "abr": 4, "may": 5, "jun": 6,
    "jul": 7, "ago": 8, "sep": 9, "set": 9, "oct": 10, "nov": 11, "dic": 12,
}  # fmt: skip


def fecha(texto: str, periodicidad: str) -> str:
    """'1950', 'T1-1994', 'Ene-1996' o '02-01-1997' a '1950-01-01', '1994-01-01'..."""
    t = str(texto).strip()
    if not t or t == "nan":
        return ""
    if periodicidad == "Anual":
        return f"{int(t):04d}-01-01"
    if periodicidad == "Trimestral":
        trimestre, anio = t.split("-")
        return f"{int(anio):04d}-{3 * int(trimestre.lstrip('Tt')) - 2:02d}-01"
    if periodicidad == "Mensual":
        mes, anio = t.split("-")
        return f"{int(anio):04d}-{MESES[mes.lower()]:02d}-01"
    dia, mes, anio = t.split("-")
    return f"{int(anio):04d}-{int(mes):02d}-{int(dia):02d}"


def main(entrada: Path) -> None:
    df = pd.read_csv(entrada, dtype=str, encoding="utf-8-sig")[list(COLUMNAS)]
    df = df.rename(columns=COLUMNAS)
    for col in ("inicio", "fin"):
        df[col] = [fecha(t, p) for t, p in zip(df[col], df["periodicidad"], strict=True)]
    df["actualizado"] = pd.to_datetime(df["actualizado"], format="%d-%m-%Y").dt.strftime("%Y-%m-%d")
    df = df.drop_duplicates("codigo").sort_values(["categoria", "subcategoria", "grupo"])
    SALIDA.parent.mkdir(exist_ok=True)
    df.to_csv(SALIDA, index=False)
    print(f"{len(df)} series en {SALIDA} (actualizado hasta {df['actualizado'].max()}).")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(Path(sys.argv[1]))
