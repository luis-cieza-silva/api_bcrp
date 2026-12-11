import math

import pandas as pd
import pytest

from tablero.transformar import (
    a_frecuencia,
    correlacion,
    frecuencia_de,
    frecuencias_posibles,
    transformar,
)


def mensual(valores, inicio="2020-01-01"):
    indice = pd.date_range(inicio, periods=len(valores), freq="MS", name="periodo")
    return pd.DataFrame({"A": valores}, index=indice)


def test_frecuencia_de():
    assert frecuencia_de("PN01273PM") == "M"
    assert frecuencia_de("pd12301md") == "D"
    with pytest.raises(ValueError):
        frecuencia_de("PN01273PX")


def test_frecuencias_posibles_empiezan_en_la_menos_frecuente():
    assert frecuencias_posibles(["M", "D"]) == ["M", "Q", "A"]
    assert frecuencias_posibles(["D"]) == ["D", "M", "Q", "A"]
    assert frecuencias_posibles(["A", "M"]) == ["A"]
    assert frecuencias_posibles([]) == []


def test_a_frecuencia_promedio_ultimo_y_suma():
    df = mensual([1.0, 2.0, 3.0, 4.0, 5.0, 6.0])
    assert a_frecuencia(df, "M", "Q", "promedio")["A"].tolist() == [2.0, 5.0]
    assert a_frecuencia(df, "M", "Q", "ultimo")["A"].tolist() == [3.0, 6.0]
    assert a_frecuencia(df, "M", "Q", "suma")["A"].tolist() == [6.0, 15.0]
    assert a_frecuencia(df, "M", "Q", "suma").index[1] == pd.Timestamp("2020-04-01")


def test_a_frecuencia_periodo_sin_datos_queda_vacio():
    df = mensual([1.0, None, None, None, None, None, 7.0])
    trimestral = a_frecuencia(df, "M", "Q", "suma")
    assert math.isnan(trimestral["A"].iloc[1])


def test_a_frecuencia_diaria_a_mensual():
    indice = pd.to_datetime(["2024-01-02", "2024-01-31", "2024-02-01"])
    df = pd.DataFrame({"A": [1.0, 3.0, 10.0]}, index=indice)
    assert a_frecuencia(df, "D", "M", "promedio")["A"].tolist() == [2.0, 10.0]


def test_a_frecuencia_no_sube():
    with pytest.raises(ValueError, match="bajar"):
        a_frecuencia(mensual([1.0]), "M", "D", "promedio")


def test_variacion_respecto_al_periodo_anterior():
    out = transformar(mensual([100.0, 110.0, 99.0]), "var_periodo", "M")
    assert math.isnan(out["A"].iloc[0])
    assert out["A"].iloc[1:].round(6).tolist() == [10.0, -10.0]


def test_variacion_interanual_mensual_por_fecha():
    df = mensual([float(i) for i in range(1, 26)])
    out = transformar(df, "var_anual", "M")
    assert out["A"].iloc[:12].isna().all()
    assert out["A"].iloc[12] == pytest.approx((13 / 1 - 1) * 100)


def test_variacion_interanual_no_compara_con_otro_anio_si_faltan_meses():
    df = mensual([100.0, 200.0, 300.0]).drop(index=pd.Timestamp("2020-02-01"))
    df.loc[pd.Timestamp("2021-02-01"), "A"] = 300.0
    df = df.sort_index()
    out = transformar(df, "var_anual", "M")
    # 2021-02 se compara con 2020-02, que falta: no con 2020-01 ni 2020-03.
    assert math.isnan(out.loc["2021-02-01", "A"])


def test_variacion_interanual_diaria_usa_el_ultimo_dato_disponible():
    indice = pd.to_datetime(["2023-03-10", "2024-03-11"])  # 2024-03-11 es lunes
    df = pd.DataFrame({"A": [100.0, 120.0]}, index=indice)
    out = transformar(df, "var_anual", "D")
    assert out["A"].iloc[1] == pytest.approx(20.0)


def test_indice_base_100():
    out = transformar(mensual([None, 50.0, 75.0]), "indice", "M")
    assert out["A"].tolist()[1:] == [100.0, 150.0]


def test_promedio_movil():
    out = transformar(mensual([1.0, 2.0, 3.0, 4.0]), "promedio_movil", "M", ventana=3)
    assert out["A"].tolist()[2:] == [2.0, 3.0]
    assert out["A"].iloc[:2].isna().all()


def test_correlacion():
    x = pd.Series([1.0, 2.0, 3.0, 4.0, None])
    y = pd.Series([2.0, 4.0, 6.0, 8.0, 1.0])
    r, n = correlacion(x, y)
    assert r == pytest.approx(1.0)
    assert n == 4
    assert math.isnan(correlacion(x[:2], y[:2])[0])
