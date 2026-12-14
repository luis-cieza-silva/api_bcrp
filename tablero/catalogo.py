"""Catálogo de series del BCRP: carga, búsqueda y etiquetas."""

from __future__ import annotations

import re
import unicodedata
from pathlib import Path

import pandas as pd

RUTA = Path(__file__).resolve().parent.parent / "datos" / "catalogo_bcrp.csv"
LETRA = {"Anual": "A", "Trimestral": "Q", "Mensual": "M", "Diaria": "D"}
CODIGO = re.compile(r"[A-Z]{2}\d{5}[A-Z][ADMQ]")


def cargar(ruta: Path = RUTA) -> pd.DataFrame:
    df = pd.read_csv(ruta, dtype=str, keep_default_na=False)
    df["inicio"] = pd.to_datetime(df["inicio"], errors="coerce")
    df["fin"] = pd.to_datetime(df["fin"], errors="coerce")
    campos = ["codigo", "nombre", "grupo", "subcategoria", "categoria"]
    df["texto"] = df[campos].agg(" ".join, axis=1).map(_simple)
    return df.set_index("codigo", drop=False)


def buscar(df: pd.DataFrame, texto: str) -> pd.DataFrame:
    """Series cuyo código, nombre, grupo o categoría contienen todas las palabras de ``texto``.

    Sin distinguir mayúsculas ni tildes.
    """
    palabras = _simple(texto).split()
    if not palabras:
        return df
    mascara = pd.Series(True, index=df.index)
    for palabra in palabras:
        mascara &= df["texto"].str.contains(palabra, regex=False)
    return df[mascara]


def solo_codigos(texto: str) -> list[str]:
    """Los códigos del BCRP de ``texto`` si no contiene otra cosa; si no, lista vacía.

    Acepta códigos separados por espacios, comas, punto y coma o saltos de línea.
    """
    partes = [p for p in re.split(r"[\s,;]+", texto.upper()) if p]
    if not partes or not all(CODIGO.fullmatch(p) for p in partes):
        return []
    return list(dict.fromkeys(partes))


def sumar(actual: list[str], nuevos: list[str], maximo: int) -> tuple[list[str], list[str]]:
    """Agrega ``nuevos`` a ``actual`` sin repetir ni pasar de ``maximo``.

    Devuelve la lista resultante y los códigos que no entraron por el tope.
    """
    faltan = [c for c in dict.fromkeys(nuevos) if c not in actual]
    libres = max(maximo - len(actual), 0)
    return actual + faltan[:libres], faltan[libres:]


def etiqueta(fila: pd.Series) -> str:
    """Texto para elegir una serie: nombre, grupo, periodicidad y código."""
    return f"{fila['nombre']} · {fila['grupo']} ({fila['periodicidad'].lower()}, {fila['codigo']})"


def nombre_corto(fila: pd.Series, largo: int = 60) -> str:
    """Nombre para leyendas y columnas: el nombre de la serie y su grupo, recortado."""
    texto = f"{fila['nombre']} — {fila['grupo']}"
    return texto if len(texto) <= largo else texto[: largo - 1] + "…"


def _simple(texto: str) -> str:
    sin_tildes = unicodedata.normalize("NFKD", texto)
    return "".join(c for c in sin_tildes if not unicodedata.combining(c)).lower()
