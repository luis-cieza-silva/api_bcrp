"""Funciones puras sobre tablas de series: cambio de frecuencia y transformaciones.

Las tablas tienen un índice de fechas (primer día de cada periodo) y una columna por
serie, como las devuelve ``perudatos.bcrp.read`` con ``periodo`` como índice.
"""

from __future__ import annotations

import pandas as pd

# De mayor a menor frecuencia.
FRECUENCIAS = {"D": "Diaria", "M": "Mensual", "Q": "Trimestral", "A": "Anual"}
_ORDEN = list(FRECUENCIAS)
_REGLA = {"M": "MS", "Q": "QS", "A": "YS"}
PERIODOS_POR_ANIO = {"M": 12, "Q": 4, "A": 1}

METODOS = {
    "promedio": "Promedio del periodo",
    "ultimo": "Último valor del periodo",
    "suma": "Suma del periodo",
}

TRANSFORMACIONES = {
    "nivel": "Nivel",
    "var_periodo": "Variación % respecto al periodo anterior",
    "var_anual": "Variación % interanual",
    "indice": "Índice (primer periodo = 100)",
    "promedio_movil": "Promedio móvil",
}


def frecuencia_de(codigo: str) -> str:
    """Letra de frecuencia de un código del BCRP: la última (A, Q, M o D)."""
    letra = codigo.strip().upper()[-1]
    if letra not in FRECUENCIAS:
        raise ValueError(f"No se reconoce la periodicidad del código {codigo}.")
    return letra


def frecuencias_posibles(frecuencias: list[str]) -> list[str]:
    """Frecuencias a las que se pueden llevar todas las series juntas.

    Solo se puede bajar de frecuencia (de diaria a mensual, no al revés), así que
    las opciones empiezan en la menos frecuente de las elegidas.
    """
    if not frecuencias:
        return []
    menor = max(_ORDEN.index(f) for f in frecuencias)
    return _ORDEN[menor:]


def a_frecuencia(df: pd.DataFrame, origen: str, destino: str, metodo: str) -> pd.DataFrame:
    """Lleva ``df`` de la frecuencia ``origen`` a ``destino`` con ``metodo``.

    Un periodo sin ningún dato queda vacío (no cero), también con la suma.
    """
    if _ORDEN.index(destino) < _ORDEN.index(origen):
        raise ValueError(
            f"No se puede pasar de {FRECUENCIAS[origen].lower()} a "
            f"{FRECUENCIAS[destino].lower()}: solo se puede bajar de frecuencia."
        )
    if destino == origen:
        return df
    grupos = df.resample(_REGLA[destino])
    if metodo == "promedio":
        out = grupos.mean()
    elif metodo == "ultimo":
        out = grupos.last()
    elif metodo == "suma":
        out = grupos.sum(min_count=1)
    else:
        raise ValueError(f"Método desconocido: {metodo}.")
    out.index.name = df.index.name
    return out


def transformar(df: pd.DataFrame, tipo: str, frecuencia: str, ventana: int = 3) -> pd.DataFrame:
    """Aplica una transformación a cada columna de ``df``."""
    if tipo == "nivel":
        return df
    if tipo == "var_periodo":
        return df.pct_change(fill_method=None) * 100
    if tipo == "var_anual":
        return _var_anual(df, frecuencia)
    if tipo == "indice":
        return df.apply(_indice)
    if tipo == "promedio_movil":
        return df.rolling(ventana, min_periods=ventana).mean()
    raise ValueError(f"Transformación desconocida: {tipo}.")


def _var_anual(df: pd.DataFrame, frecuencia: str) -> pd.DataFrame:
    if frecuencia in PERIODOS_POR_ANIO:
        # Por fecha y no por posición: si faltan periodos, no se compara con otro año.
        anterior = df.copy()
        anterior.index = anterior.index + pd.DateOffset(years=1)
        anterior = anterior.reindex(df.index)
    else:
        # Diaria: el último dato disponible hasta la misma fecha del año anterior.
        anterior = pd.DataFrame(
            {
                col: df[col]
                .dropna()
                .reindex(df.index - pd.DateOffset(years=1), method="ffill")
                .to_numpy()
                for col in df.columns
            },
            index=df.index,
        )
    return (df / anterior - 1) * 100


def _indice(serie: pd.Series) -> pd.Series:
    validos = serie.dropna()
    if validos.empty or validos.iloc[0] == 0:
        return serie * float("nan")
    return serie / validos.iloc[0] * 100


def recortar(df: pd.DataFrame, inicio: pd.Timestamp, fin: pd.Timestamp) -> pd.DataFrame:
    return df.loc[(df.index >= inicio) & (df.index <= fin)]


def correlacion(x: pd.Series, y: pd.Series) -> tuple[float, int]:
    """Correlación de Pearson y número de periodos con dato en ambas series."""
    pares = pd.concat([x, y], axis=1).dropna()
    if len(pares) < 3:
        return float("nan"), len(pares)
    return float(pares.iloc[:, 0].corr(pares.iloc[:, 1])), len(pares)
