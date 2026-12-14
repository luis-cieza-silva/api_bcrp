import math

import pandas as pd
import pytest

from tablero.transformar import (
    a_frecuencia,
    correlacion,
    frecuencia_de,
    frecuencia_inicial,
    motivo_oculta,
    nota_promedio,
    se_puede_ver,
)


def mensual(valores, inicio="2020-01-01"):
    indice = pd.date_range(inicio, periods=len(valores), freq="MS", name="periodo")
    return pd.DataFrame({"A": valores}, index=indice)


def test_frecuencia_de():
    assert frecuencia_de("PN01273PM") == "M"
    assert frecuencia_de("pd12301md") == "D"
    with pytest.raises(ValueError):
        frecuencia_de("PN01273PX")


def test_se_puede_ver_solo_bajando_de_frecuencia():
    assert se_puede_ver("D", "M")
    assert se_puede_ver("M", "M")
    assert se_puede_ver("M", "A")
    assert not se_puede_ver("A", "M")
    assert not se_puede_ver("Q", "M")


def test_frecuencia_inicial_la_mas_comun_y_en_empate_la_menos_frecuente():
    assert frecuencia_inicial(["M", "M", "A"]) == "M"
    assert frecuencia_inicial(["D", "M"]) == "M"
    assert frecuencia_inicial(["D", "D", "M"]) == "D"
    assert frecuencia_inicial([]) == "M"


def test_motivo_oculta():
    assert motivo_oculta("A", "M") == (
        "No se publica por mes, solo una vez al año. Cambia la frecuencia a Anual para verla."
    )
    assert motivo_oculta("Q", "M").endswith("a Trimestral o Anual para verla.")
    assert motivo_oculta("M", "D") == (
        "No se publica por día, solo cada mes. "
        "Cambia la frecuencia a Mensual, Trimestral o Anual para verla."
    )


def test_nota_promedio():
    assert nota_promedio(["D", "M"], "M") == "Las series diarias se muestran como promedio mensual."
    assert nota_promedio(["D", "M", "A"], "A") == (
        "Las series diarias y mensuales se muestran como promedio anual."
    )
    assert nota_promedio(["D", "M", "Q"], "A") == (
        "Las series diarias, mensuales y trimestrales se muestran como promedio anual."
    )
    assert nota_promedio(["M", "A"], "M") == ""


def test_a_frecuencia_promedio():
    df = mensual([1.0, 2.0, 3.0, 4.0, 5.0, 6.0])
    trimestral = a_frecuencia(df, "M", "Q")
    assert trimestral["A"].tolist() == [2.0, 5.0]
    assert trimestral.index[1] == pd.Timestamp("2020-04-01")


def test_a_frecuencia_periodo_sin_datos_queda_vacio():
    df = mensual([1.0, None, None, None, None, None, 7.0])
    assert math.isnan(a_frecuencia(df, "M", "Q")["A"].iloc[1])


def test_a_frecuencia_diaria_a_mensual():
    indice = pd.to_datetime(["2024-01-02", "2024-01-31", "2024-02-01"])
    df = pd.DataFrame({"A": [1.0, 3.0, 10.0]}, index=indice)
    assert a_frecuencia(df, "D", "M")["A"].tolist() == [2.0, 10.0]


def test_a_frecuencia_no_sube():
    with pytest.raises(ValueError, match="bajar"):
        a_frecuencia(mensual([1.0]), "M", "D")


def test_correlacion():
    x = pd.Series([1.0, 2.0, 3.0, 4.0, None])
    y = pd.Series([2.0, 4.0, 6.0, 8.0, 1.0])
    r, n = correlacion(x, y)
    assert r == pytest.approx(1.0)
    assert n == 4
    assert math.isnan(correlacion(x[:2], y[:2])[0])
