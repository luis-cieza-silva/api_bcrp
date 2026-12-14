import pandas as pd

from tablero import catalogo as cat


def test_catalogo_completo_y_sin_codigos_repetidos():
    df = cat.cargar()
    assert len(df) > 17_000
    assert df["codigo"].is_unique
    assert set(df["periodicidad"]) == {"Anual", "Trimestral", "Mensual", "Diaria"}
    assert df["codigo"].str.fullmatch(r"[A-Z]{2}\d{5}[A-Z]{2}").all()
    assert df["inicio"].notna().all()


def test_letra_del_codigo_coincide_con_la_periodicidad():
    df = cat.cargar()
    assert (df["codigo"].str[-1] == df["periodicidad"].map(cat.LETRA)).all()


def test_buscar_sin_tildes_ni_mayusculas_y_con_todas_las_palabras():
    df = cat.cargar()
    inflacion = cat.buscar(df, "INFLACION ipc")
    assert "PN01273PM" in inflacion.index
    assert len(cat.buscar(df, "pn01273pm")) == 1
    assert len(cat.buscar(df, "   ")) == len(df)


def test_etiquetas():
    fila = pd.Series(
        {"codigo": "X", "nombre": "IPC", "grupo": "Precios " * 20, "periodicidad": "Mensual"}
    )
    assert cat.etiqueta(fila).endswith("(mensual, X)")
    assert len(cat.nombre_corto(fila)) == 60


def test_solo_codigos():
    assert cat.solo_codigos("pn01273pm, PD12301MD;\nPN01273PM") == ["PN01273PM", "PD12301MD"]
    assert cat.solo_codigos("PN01273PM cobre") == []
    assert cat.solo_codigos("cobre") == []
    assert cat.solo_codigos("  ") == []


def test_sumar_sin_repetir_ni_pasar_el_tope():
    lista, fuera = cat.sumar(["A", "B"], ["B", "C", "D", "C"], 3)
    assert lista == ["A", "B", "C"]
    assert fuera == ["D"]
    assert cat.sumar(["A"], [], 3) == (["A"], [])
    assert cat.sumar(["A", "B"], ["C"], 2) == (["A", "B"], ["C"])
