"""Funciones puras sobre tablas de series: frecuencias y correlación.

Las tablas tienen un índice de fechas (primer día de cada periodo) y una columna por
serie, como las devuelve ``perudatos.bcrp.read`` con ``periodo`` como índice.
"""

from __future__ import annotations

from collections import Counter

import pandas as pd

# De mayor a menor frecuencia.
FRECUENCIAS = {"D": "Diaria", "M": "Mensual", "Q": "Trimestral", "A": "Anual"}
_ORDEN = list(FRECUENCIAS)
_REGLA = {"M": "MS", "Q": "QS", "A": "YS"}
_POR = {"D": "por día", "M": "por mes", "Q": "por trimestre", "A": "por año"}
_CADA = {"D": "cada día", "M": "cada mes", "Q": "cada trimestre", "A": "una vez al año"}
_PLURAL = {"D": "diarias", "M": "mensuales", "Q": "trimestrales"}
_ADJETIVO = {"M": "mensual", "Q": "trimestral", "A": "anual"}


def frecuencia_de(codigo: str) -> str:
    """Letra de frecuencia de un código del BCRP: la última (A, Q, M o D)."""
    letra = codigo.strip().upper()[-1]
    if letra not in FRECUENCIAS:
        raise ValueError(f"No se reconoce la periodicidad del código {codigo}.")
    return letra


def se_puede_ver(origen: str, destino: str) -> bool:
    """Si una serie de frecuencia ``origen`` se puede mostrar en ``destino``.

    Solo se puede bajar de frecuencia (de diaria a mensual), no subir: una serie anual
    no tiene datos mensuales.
    """
    return _ORDEN.index(origen) <= _ORDEN.index(destino)


def frecuencia_inicial(frecuencias: list[str]) -> str:
    """La frecuencia más común entre las series; en empate, la menos frecuente.

    En empate se elige la menos frecuente porque así se ven todas las empatadas.
    """
    if not frecuencias:
        return "M"
    cuenta = Counter(frecuencias)
    return max(cuenta, key=lambda f: (cuenta[f], _ORDEN.index(f)))


def motivo_oculta(origen: str, destino: str) -> str:
    """Por qué una serie no se muestra en la frecuencia ``destino`` y cómo verla."""
    opciones = [FRECUENCIAS[f] for f in _ORDEN[_ORDEN.index(origen) :]]
    cambio = _enumerar(opciones, "o")
    return (
        f"No se publica {_POR[destino]}, solo {_CADA[origen]}. "
        f"Cambia la frecuencia a {cambio} para verla."
    )


def nota_promedio(frecuencias: list[str], destino: str) -> str:
    """Aviso de qué series se promedian para llegar a ``destino``; vacío si ninguna."""
    convertidas = [f for f in _ORDEN if f in frecuencias and f != destino]
    convertidas = [f for f in convertidas if se_puede_ver(f, destino)]
    if not convertidas:
        return ""
    plurales = _enumerar([_PLURAL[f] for f in convertidas], "y")
    return f"Las series {plurales} se muestran como promedio {_ADJETIVO[destino]}."


def _enumerar(palabras: list[str], conjuncion: str) -> str:
    """'a', 'a y b', 'a, b y c'."""
    if len(palabras) == 1:
        return palabras[0]
    return f"{', '.join(palabras[:-1])} {conjuncion} {palabras[-1]}"


def a_frecuencia(df: pd.DataFrame, origen: str, destino: str) -> pd.DataFrame:
    """Lleva ``df`` de la frecuencia ``origen`` a ``destino`` con el promedio del periodo.

    Un periodo sin ningún dato queda vacío.
    """
    if not se_puede_ver(origen, destino):
        raise ValueError(
            f"No se puede pasar de {FRECUENCIAS[origen].lower()} a "
            f"{FRECUENCIAS[destino].lower()}: solo se puede bajar de frecuencia."
        )
    if destino == origen:
        return df
    out = df.resample(_REGLA[destino]).mean()
    out.index.name = df.index.name
    return out


def correlacion(x: pd.Series, y: pd.Series) -> tuple[float, int]:
    """Correlación de Pearson y número de periodos con dato en ambas series."""
    pares = pd.concat([x, y], axis=1).dropna()
    if len(pares) < 3:
        return float("nan"), len(pares)
    return float(pares.iloc[:, 0].corr(pares.iloc[:, 1])), len(pares)
