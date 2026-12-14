"""Tablero de series del BCRP. Corre con: uv run streamlit run app.py"""

from __future__ import annotations

import io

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
MAX_FILAS = 1000  # filas de resultados que se muestran en el diálogo
POR_DEFECTO = ["PN01273PM", "PD12301MD"]  # inflación a 12 meses y tasa de referencia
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


def agregar(codigos: list[str]) -> None:
    lista, fuera = cat.sumar(st.session_state.seleccion, codigos, MAX_SERIES)
    st.session_state.seleccion = lista
    if fuera:
        st.session_state.aviso = (
            f"El tablero admite hasta {MAX_SERIES} series. No se agregaron: {', '.join(fuera)}."
        )


def quitar(codigo: str) -> None:
    st.session_state.seleccion = [c for c in st.session_state.seleccion if c != codigo]


def etiqueta(codigo: str) -> str:
    if codigo in catalogo.index:
        return cat.etiqueta(catalogo.loc[codigo])
    return f"{codigo} (fuera del catálogo)"


@st.dialog("Agregar series", width="large")
def dialogo_agregar() -> None:
    elegidas = st.session_state.seleccion
    libres = MAX_SERIES - len(elegidas)
    st.caption(f"Puedes agregar {libres} más (máximo {MAX_SERIES}).")
    texto = st.text_input(
        "Buscar",
        key="busqueda",
        placeholder="inflación, cobre, tipo de cambio… o pega códigos: PN01273PM PD12301MD",
    )

    if codigos := cat.solo_codigos(texto):
        nuevos = [c for c in codigos if c not in elegidas]
        for codigo in codigos:
            st.markdown(f"- {etiqueta(codigo)}" + (" · ya está" if codigo not in nuevos else ""))
        if st.button(
            f"Agregar ({len(nuevos)})", type="primary", disabled=not nuevos or libres == 0
        ):
            agregar(nuevos)
            st.rerun()
        return

    filtrado = cat.buscar(catalogo, texto)
    with st.expander("Más filtros"):
        c1, c2, c3 = st.columns(3)
        categoria = c1.selectbox("Categoría", ["Todas", *sorted(filtrado["categoria"].unique())])
        if categoria != "Todas":
            filtrado = filtrado[filtrado["categoria"] == categoria]
        presentes = set(filtrado["periodicidad"])
        periodicidad = c2.selectbox(
            "Periodicidad", ["Todas", *[p for p in FRECUENCIAS.values() if p in presentes]]
        )
        if periodicidad != "Todas":
            filtrado = filtrado[filtrado["periodicidad"] == periodicidad]
        subcategoria = c3.selectbox(
            "Subcategoría", ["Todas", *sorted(filtrado["subcategoria"].unique())]
        )
        if subcategoria != "Todas":
            filtrado = filtrado[filtrado["subcategoria"] == subcategoria]

    filtrado = filtrado[~filtrado["codigo"].isin(elegidas)]
    if filtrado.empty:
        st.info(
            "No hay series con esa búsqueda. "
            f"Prueba otras palabras o búscala en [Datero]({DATERO})."
        )
        return
    vista = filtrado.head(MAX_FILAS)[
        ["nombre", "grupo", "periodicidad", "inicio", "fin", "codigo"]
    ].reset_index(drop=True)
    # La clave cambia con la búsqueda para que no quede marcada una fila que ya es otra serie.
    clave = hash((texto, categoria, periodicidad, subcategoria, tuple(elegidas)))
    evento = st.dataframe(
        vista,
        key=f"resultados-{clave}",
        on_select="rerun",
        selection_mode="multi-row",
        hide_index=True,
        width="stretch",
        height=380,
        column_config={
            "nombre": st.column_config.TextColumn("Serie", width="large"),
            "grupo": st.column_config.TextColumn("Grupo", width="medium"),
            "periodicidad": "Periodicidad",
            "inicio": st.column_config.DateColumn("Desde", format="YYYY-MM"),
            "fin": st.column_config.DateColumn("Hasta", format="YYYY-MM"),
            "codigo": "Código",
        },
    )
    marcadas = vista.loc[evento.selection.rows, "codigo"].tolist()
    total = f"{len(filtrado):,}".replace(",", " ")
    c1, c2 = st.columns([3, 1], vertical_alignment="center")
    c1.caption(
        f"{total} series encontradas"
        + (f", se muestran las primeras {MAX_FILAS}." if len(filtrado) > MAX_FILAS else ".")
        + " Marca las casillas de la izquierda."
    )
    if len(marcadas) > libres:
        c1.warning(f"Marcaste {len(marcadas)}, pero solo caben {libres} más.")
    if c2.button(
        f"Agregar ({len(marcadas)})",
        type="primary",
        width="stretch",
        disabled=not marcadas or len(marcadas) > libres,
    ):
        agregar(marcadas)
        st.rerun()


# --- Barra lateral: series -------------------------------------------------------------
with st.sidebar:
    elegidas = st.session_state.seleccion
    st.header(f"Tus series ({len(elegidas)}/{MAX_SERIES})")
    for codigo in elegidas:
        c1, c2 = st.columns([7, 1], vertical_alignment="center")
        if codigo in catalogo.index:
            fila = catalogo.loc[codigo]
            c1.markdown(
                f"{fila['nombre']}  \n:gray[{fila['grupo']} · {fila['periodicidad'].lower()}]"
            )
        else:
            c1.markdown(f"{codigo}  \n:gray[fuera del catálogo]")
        c2.button(
            "✕", key=f"quitar-{codigo}", on_click=quitar, args=(codigo,), help=f"Quitar {codigo}"
        )
    if aviso := st.session_state.pop("aviso", None):
        st.warning(aviso)
    lleno = len(elegidas) >= MAX_SERIES
    if st.button(
        "Agregar series",
        icon=":material/add:",
        type="primary",
        width="stretch",
        disabled=lleno,
        help=f"Quita alguna para agregar otra: el máximo es {MAX_SERIES}." if lleno else None,
    ):
        dialogo_agregar()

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
    st.info("Usa **Agregar series** en la barra lateral para empezar.")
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
    st.error(f"{error}\n\nQuítala con ✕ en la barra lateral para seguir.")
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
