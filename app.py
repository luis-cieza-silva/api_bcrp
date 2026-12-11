"""Tablero de series del BCRP. Corre con: uv run streamlit run app.py"""

from __future__ import annotations

import io
import re

import pandas as pd
import streamlit as st
from perudatos.core.errors import PerudatosError

from tablero import catalogo as cat
from tablero import graficos
from tablero.datos import descargar
from tablero.transformar import (
    FRECUENCIAS,
    METODOS,
    TRANSFORMACIONES,
    a_frecuencia,
    correlacion,
    frecuencia_de,
    frecuencias_posibles,
    transformar,
)

MAX_SERIES = 8
POR_DEFECTO = ["PN01273PM", "PD12301MD"]  # inflación a 12 meses y tasa de referencia
CODIGO = re.compile(r"[A-Z]{2}\d{5}[A-Z]{2}")
DATERO = "https://datero-hub.com"
PERUDATOS = "https://github.com/luis-cieza-silva/perudatos"

st.set_page_config(page_title="Tablero BCRP", page_icon="📈", layout="wide")
st.markdown(
    """
<style>
  .block-container {padding-top: 2rem; max-width: 1400px;}
  [data-testid="stMetric"] {background: #F6F8FB; border: 1px solid #E6EAF0;
      border-radius: 10px; padding: 0.8rem 1rem;}
  [data-testid="stMetricLabel"] p {font-size: 0.85rem; color: #4A5565;}
  .encabezado h1 {margin-bottom: 0; font-size: 2rem;}
  .encabezado p {color: #5C6B73; margin-top: 0.2rem;}
</style>
""",
    unsafe_allow_html=True,
)


@st.cache_data(show_spinner=False)
def cargar_catalogo() -> pd.DataFrame:
    return cat.cargar()


@st.cache_data(ttl=6 * 3600, show_spinner=False)
def bajar(codigos: tuple[str, ...], inicio: str, fin: str):
    tablas = descargar(codigos, inicio, fin)
    nombres = {k: v for df in tablas.values() for k, v in df.attrs.get("names", {}).items()}
    return tablas, nombres


catalogo = cargar_catalogo()
if "seleccion" not in st.session_state:
    st.session_state.seleccion = POR_DEFECTO.copy()


def agregar_codigos() -> None:
    texto = st.session_state.codigos_manual.upper()
    nuevos = [c for c in re.split(r"[\s,;\-]+", texto) if c]
    malos = [c for c in nuevos if not CODIGO.fullmatch(c)]
    if malos:
        st.session_state.aviso = f"No parecen códigos del BCRP: {', '.join(malos)}."
        return
    actual = st.session_state.seleccion
    st.session_state.seleccion = (actual + [c for c in nuevos if c not in actual])[:MAX_SERIES]
    st.session_state.codigos_manual = ""


def etiqueta(codigo: str) -> str:
    if codigo in catalogo.index:
        return cat.etiqueta(catalogo.loc[codigo])
    return f"{codigo} (fuera del catálogo)"


# --- Barra lateral: series -------------------------------------------------------------
with st.sidebar:
    st.header("Series")
    busqueda = st.text_input("Buscar", placeholder="inflación, cobre, tipo de cambio…")
    filtrado = cat.buscar(catalogo, busqueda)
    c1, c2 = st.columns(2)
    categorias = ["Todas", *sorted(filtrado["categoria"].unique())]
    categoria = c1.selectbox("Categoría", categorias)
    if categoria != "Todas":
        filtrado = filtrado[filtrado["categoria"] == categoria]
    periodicidades = [
        "Todas",
        *[p for p in FRECUENCIAS.values() if p in set(filtrado["periodicidad"])],
    ]
    periodicidad = c2.selectbox("Periodicidad", periodicidades)
    if periodicidad != "Todas":
        filtrado = filtrado[filtrado["periodicidad"] == periodicidad]
    subcategorias = ["Todas", *sorted(filtrado["subcategoria"].unique())]
    subcategoria = st.selectbox("Subcategoría", subcategorias)
    if subcategoria != "Todas":
        filtrado = filtrado[filtrado["subcategoria"] == subcategoria]

    opciones = list(dict.fromkeys([*st.session_state.seleccion, *filtrado["codigo"][:400]]))
    st.multiselect(
        f"Elige hasta {MAX_SERIES} series ({len(filtrado):,} encontradas)".replace(",", " "),
        opciones,
        key="seleccion",
        format_func=etiqueta,
        max_selections=MAX_SERIES,
    )
    with st.expander("Agregar por código"):
        st.text_input("Códigos", key="codigos_manual", placeholder="PN38714BM PN01652XM")
        st.button("Agregar", on_click=agregar_codigos)
        if aviso := st.session_state.pop("aviso", None):
            st.warning(aviso)
        st.caption(f"¿No encuentras una serie? Búscala en [Datero]({DATERO}).")

seleccion: list[str] = st.session_state.seleccion

# --- Encabezado ------------------------------------------------------------------------
st.markdown(
    f"""
<div class="encabezado">
  <h1>📈 Tablero de series del BCRP</h1>
  <p>Mira, transforma y cruza series del Banco Central de Reserva del Perú.
  Datos en vivo de su API con <a href="{PERUDATOS}">perudatos</a>.</p>
</div>
""",
    unsafe_allow_html=True,
)

if not seleccion:
    st.info("Elige una o más series en la barra lateral para empezar.")
    st.stop()

# --- Barra lateral: periodo y transformaciones -----------------------------------------
en_catalogo = catalogo.loc[[c for c in seleccion if c in catalogo.index]]
hoy = pd.Timestamp.today()
anio_min = int(en_catalogo["inicio"].min().year) if not en_catalogo.empty else 1990
anio_max = int(en_catalogo["fin"].max().year) if not en_catalogo.empty else hoy.year
anio_max = max(anio_max, anio_min)
frecuencias = [frecuencia_de(c) for c in seleccion]
posibles = frecuencias_posibles(frecuencias)

with st.sidebar:
    st.header("Ajustes")
    desde, hasta = st.slider(
        "Años",
        min_value=anio_min,
        max_value=anio_max,
        value=(max(anio_min, anio_max - 15), anio_max),
    )
    destino = st.selectbox(
        "Frecuencia común",
        posibles,
        format_func=lambda f: FRECUENCIAS[f],
        help="Para cruzar series de distinta periodicidad, se llevan a la menos frecuente.",
    )
    metodo = "promedio"
    if any(f != destino for f in frecuencias):
        metodo = st.selectbox("Cómo agrupar", list(METODOS), format_func=METODOS.get)
    tipo = st.selectbox("Transformación", list(TRANSFORMACIONES), format_func=TRANSFORMACIONES.get)
    ventana = 3
    if tipo == "promedio_movil":
        ventana = st.number_input("Periodos del promedio", min_value=2, max_value=60, value=3)

# --- Datos -----------------------------------------------------------------------------
# Se pide un año antes para que la variación interanual tenga con qué comparar.
inicio = f"{desde - 1 if tipo in ('var_anual', 'var_periodo') else desde}-01-01"
try:
    with st.spinner("Consultando al BCRP…"):
        tablas, nombres_api = bajar(tuple(seleccion), inicio, f"{hasta}-12-31")
except PerudatosError as error:
    st.error(f"{error}\n\nQuita la serie de la lista de la izquierda para seguir.")
    st.stop()

partes = [a_frecuencia(df, f, destino, metodo) for f, df in tablas.items()]
nivel = pd.concat(partes, axis=1).sort_index()[seleccion]
datos = transformar(nivel, tipo, destino, ventana)
datos = datos[datos.index >= pd.Timestamp(f"{desde}-01-01")].dropna(how="all")


def nombre(codigo: str) -> str:
    if codigo in catalogo.index:
        return cat.nombre_corto(catalogo.loc[codigo])
    return nombres_api.get(codigo, codigo)


nombres = {c: nombre(c) for c in seleccion}

if datos.empty:
    st.warning("Las series elegidas no tienen datos en ese periodo.")
    st.stop()

# --- Indicadores -----------------------------------------------------------------------
columnas = st.columns(min(len(seleccion), 4))
for i, codigo in enumerate(seleccion):
    serie = datos[codigo].dropna()
    with columnas[i % len(columnas)]:
        if serie.empty:
            st.metric(nombres[codigo], "sin datos")
            continue
        delta = serie.iloc[-1] - serie.iloc[-2] if len(serie) > 1 else None
        st.metric(
            nombres[codigo],
            f"{serie.iloc[-1]:,.2f}",
            None if delta is None else f"{delta:+,.2f}",
            help=f"{codigo}. Último dato: {serie.index[-1]:%d/%m/%Y}. "
            "La variación es respecto al dato anterior.",
        )

st.caption(
    f"{FRECUENCIAS[destino]} · {TRANSFORMACIONES[tipo]}"
    + (f" · {METODOS[metodo].lower()}" if any(f != destino for f in frecuencias) else "")
    + f" · {desde} a {hasta}"
)

# --- Pestañas --------------------------------------------------------------------------
evolucion, comparar, dispersion, tabla, series = st.tabs(
    ["Evolución", "Comparar", "Dispersión", "Datos", "Sobre las series"]
)
titulo_y = "%" if tipo in ("var_periodo", "var_anual") else ""

with evolucion:
    st.plotly_chart(graficos.lineas(datos, nombres, titulo_y), width="stretch")

with comparar:
    if len(seleccion) < 2:
        st.info("Elige al menos dos series para compararlas en dos ejes.")
    else:
        c1, c2 = st.columns(2)
        izq = c1.selectbox("Eje izquierdo", seleccion, format_func=nombres.get, key="izq")
        der = c2.selectbox(
            "Eje derecho", [c for c in seleccion if c != izq], format_func=nombres.get, key="der"
        )
        st.plotly_chart(graficos.doble_eje(datos, izq, der, nombres), width="stretch")

with dispersion:
    if len(seleccion) < 2:
        st.info("Elige al menos dos series para ver cómo se relacionan.")
    else:
        c1, c2, c3 = st.columns([2, 2, 1])
        x = c1.selectbox("Eje X", seleccion, format_func=nombres.get, key="x")
        y = c2.selectbox(
            "Eje Y", [c for c in seleccion if c != x], format_func=nombres.get, key="y"
        )
        r, n = correlacion(datos[x], datos[y])
        c3.metric(
            "Correlación", "—" if pd.isna(r) else f"{r:.2f}", help=f"{n} periodos con ambos datos."
        )
        st.plotly_chart(graficos.dispersion(datos, x, y, nombres), width="stretch")

with tabla:
    vista = datos.rename(columns=lambda c: f"{nombres[c]} ({c})")
    vista.index = vista.index.strftime("%Y-%m-%d" if destino == "D" else "%Y-%m")
    st.dataframe(vista, width="stretch", height=420)
    salida = datos.copy()
    salida.index.name = "periodo"
    c1, c2, _ = st.columns([1, 1, 4])
    c1.download_button(
        "Descargar CSV",
        salida.to_csv().encode("utf-8-sig"),
        file_name="series_bcrp.csv",
        mime="text/csv",
    )
    libro = io.BytesIO()
    with pd.ExcelWriter(libro, engine="openpyxl") as excel:
        salida.to_excel(excel, sheet_name="datos")
        pd.DataFrame({"codigo": seleccion, "nombre": [nombres[c] for c in seleccion]}).to_excel(
            excel, sheet_name="series", index=False
        )
    c2.download_button(
        "Descargar Excel",
        libro.getvalue(),
        file_name="series_bcrp.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )

with series:
    fichas = catalogo.loc[
        [c for c in seleccion if c in catalogo.index],
        ["codigo", "nombre", "grupo", "categoria", "subcategoria", "periodicidad", "inicio", "fin"],
    ]
    st.dataframe(
        fichas,
        hide_index=True,
        width="stretch",
        column_config={
            "inicio": st.column_config.DateColumn("Desde", format="YYYY-MM"),
            "fin": st.column_config.DateColumn("Hasta", format="YYYY-MM"),
        },
    )
    corte = catalogo["actualizado"].max()
    st.caption(
        f"Catálogo de {len(catalogo):,} series con corte al {corte}. ".replace(",", " ")
        + f"Los datos se consultan en vivo. Para buscar más series, usa [Datero]({DATERO}); "
        + f"para descargarlas desde Python, [perudatos]({PERUDATOS})."
    )

st.divider()
st.caption(f"{graficos.FUENTE} Código en GitHub: luis-cieza-silva/api_bcrp.")
