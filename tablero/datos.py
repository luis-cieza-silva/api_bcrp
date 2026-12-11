"""Descarga de series con perudatos.bcrp, una consulta por periodicidad."""

from __future__ import annotations

from collections import defaultdict

import pandas as pd
from perudatos import bcrp

from tablero.transformar import frecuencia_de


def descargar(codigos: tuple[str, ...], inicio: str, fin: str) -> dict[str, pd.DataFrame]:
    """Una tabla por frecuencia (``{"M": df, "D": df}``), con ``periodo`` como índice.

    El BCRP no devuelve juntas series de distinta periodicidad, así que se piden por
    separado. Los nombres de cada serie quedan en ``df.attrs["names"]``.
    """
    grupos: dict[str, list[str]] = defaultdict(list)
    for codigo in codigos:
        grupos[frecuencia_de(codigo)].append(codigo)
    tablas = {}
    for frecuencia, lista in grupos.items():
        df = bcrp.read(lista, inicio, fin)
        nombres = df.attrs.get("names", {})
        df = df.set_index("periodo")
        df.attrs["names"] = nombres
        tablas[frecuencia] = df
    return tablas
