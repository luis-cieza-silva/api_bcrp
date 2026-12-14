"""Tablero de series del BCRP. Corre con: uv run streamlit run app.py"""

from __future__ import annotations

import io
from html import escape

import pandas as pd
import streamlit as st
from perudatos.core.errors import PerudatosError

from tablero import catalogo as cat
from tablero import graficos
from tablero.datos import descargar
from tablero.transformar import (
    FRECUENCIAS,
    a_frecuencia,
    correlacion,
    frecuencia_de,
    frecuencia_inicial,
    motivo_oculta,
    nota_promedio,
    se_puede_ver,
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
  [class*="st-key-serie-"] {background: #FFFFFF; border: 1px solid #E3E7ED;
      border-left: 4px solid var(--color, #C9CED6); border-radius: 8px;
      padding: 0.55rem 0.35rem 0.6rem 0.75rem; gap: 0.3rem;
      flex-wrap: nowrap !important; align-items: flex-start;}
  [class*="st-key-serie-"] > div:first-child {flex: 1 1 auto; min-width: 0;}
  [class*="st-key-serie-"] > div:last-child {flex: none; width: auto;}
  [class*="st-key-serie-"].oculta, [class*="st-key-serie-"]:has(.oculta) {
      background: transparent; border-style: dashed; border-left-style: solid;}
  [class*="st-key-serie-"] [data-testid="stMarkdownContainer"],
  [class*="st-key-serie-"] [data-testid="stMarkdown"] {margin-bottom: 0 !important;}
  .serie {line-height: 1.3; min-width: 0; padding-bottom: 0.15rem;}
  .serie .nombre {font-weight: 600; font-size: 0.9rem; color: #1F2A37;
      display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical;
      overflow: hidden;}
  .serie .detalle {font-size: 0.78rem; color: #6B7785; margin-top: 0.15rem;
      display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical;
      overflow: hidden;}
  .serie .chip {display: inline-block; font-size: 0.68rem; font-weight: 600;
      letter-spacing: 0.02em; text-transform: uppercase; color: #4A5565;
      background: #EEF1F5; border-radius: 999px; padding: 0.05rem 0.45rem;
      margin-top: 0.35rem;}
  .serie.oculta .nombre {color: #8A94A0; font-weight: 500;}
  .serie.oculta .detalle {color: #8A94A0; -webkit-line-clamp: unset;}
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


def fila_serie(codigo: str, nota: str | None) -> str:
    """HTML de una serie en la barra lateral: nombre, grupo y periodicidad.

    Con ``nota`` la serie no se dibuja con la frecuencia elegida: va en gris con la nota.
    """
    if codigo in catalogo.index:
        fila = catalogo.loc[codigo]
        titulo, grupo, periodicidad = fila["nombre"], fila["grupo"], fila["periodicidad"]
        completo = f"{titulo} — {grupo} ({codigo})"
    else:
        titulo, grupo, completo = codigo, "Fuera del catálogo", codigo
        periodicidad = FRECUENCIAS[frecuencias[codigo]]
    clase = "serie oculta" if nota else "serie"
    return (
        f'<div class="{clase}" title="{escape(completo)}">'
        f'<div class="nombre">{escape(titulo)}</div>'
        f'<div class="detalle">{escape(nota or grupo)}</div>'
        f'<div><span class="chip">{escape(periodicidad)}</span></div></div>'
    )


seleccion: list[str] = st.session_state.seleccion
frecuencias = {c: frecuencia_de(c) for c in seleccion}
if st.session_state.get("frecuencia") is None:
    st.session_state.frecuencia = frecuencia_inicial(list(frecuencias.values()))
destino: str = st.session_state.frecuencia
visibles = [c for c in seleccion if se_puede_ver(frecuencias[c], destino)]

# --- Barra lateral ---------------------------------------------------------------------
with st.sidebar:
    st.header(f"Tus series ({len(seleccion)}/{MAX_SERIES})")
    colores = {c: graficos.PALETA[i % len(graficos.PALETA)] for i, c in enumerate(visibles)}
    st.markdown(
        "<style>"
        + "".join(f".st-key-serie-{c} {{--color: {color};}}" for c, color in colores.items())
        + "</style>",
        unsafe_allow_html=True,
    )
    for codigo in seleccion:
        nota = None if codigo in colores else motivo_oculta(frecuencias[codigo], destino)
        with st.container(key=f"serie-{codigo}", horizontal=True):
            st.markdown(fila_serie(codigo, nota), unsafe_allow_html=True, width="stretch")
            st.button(
                ":material/close:",
                key=f"quitar-{codigo}",
                type="tertiary",
                on_click=quitar,
                args=(codigo,),
                help="Quitar esta serie",
            )
    if aviso := st.session_state.pop("aviso", None):
        st.warning(aviso)
    lleno = len(seleccion) >= MAX_SERIES
    if st.button(
        "Agregar series",
        icon=":material/add:",
        type="primary",
        width="stretch",
        disabled=lleno,
        help=f"Quita alguna para agregar otra: el máximo es {MAX_SERIES}." if lleno else None,
    ):
        dialogo_agregar()

    st.header("Ajustes")
    st.segmented_control(
        "Frecuencia",
        list(FRECUENCIAS),
        key="frecuencia",
        format_func=FRECUENCIAS.get,
        help="Las series que no se publican con esta frecuencia quedan en gris y no se dibujan.",
    )
    en_catalogo = catalogo.loc[[c for c in visibles if c in catalogo.index]]
    hoy = pd.Timestamp.today()
    anio_min = int(en_catalogo["inicio"].min().year) if not en_catalogo.empty else 1990
    anio_max = int(en_catalogo["fin"].max().year) if not en_catalogo.empty else hoy.year
    anio_max = max(anio_max, anio_min)
    desde, hasta = st.slider(
        "Años",
        min_value=anio_min,
        max_value=anio_max,
        value=(max(anio_min, anio_max - 15), anio_max),
    )

# --- Encabezado ------------------------------------------------------------------------
st.markdown(
    f"""
<div class="encabezado">
  <h1>📈 Tablero de series del BCRP</h1>
  <p>Mira y cruza series del Banco Central de Reserva del Perú.
  Datos en vivo de su API con <a href="{PERUDATOS}">perudatos</a>.</p>
</div>
""",
    unsafe_allow_html=True,
)

if not seleccion:
    st.info("Usa **Agregar series** en la barra lateral para empezar.")
    st.stop()

if not visibles:
    st.info(
        f"Ninguna de tus series se publica con frecuencia {FRECUENCIAS[destino].lower()}. "
        "Elige otra frecuencia en la barra lateral."
    )
    st.stop()

# --- Datos -----------------------------------------------------------------------------
try:
    with st.spinner("Consultando al BCRP…"):
        tablas, nombres_api = bajar(tuple(visibles), f"{desde}-01-01", f"{hasta}-12-31")
except PerudatosError as error:
    st.error(f"{error}\n\nQuítala de la barra lateral para seguir.")
    st.stop()

partes = [a_frecuencia(df, f, destino) for f, df in tablas.items()]
datos = pd.concat(partes, axis=1).sort_index()[visibles].dropna(how="all")


def nombre(codigo: str) -> str:
    if codigo in catalogo.index:
        return cat.nombre_corto(catalogo.loc[codigo])
    return nombres_api.get(codigo, codigo)


nombres = {c: nombre(c) for c in visibles}

if datos.empty:
    st.warning("Las series elegidas no tienen datos en ese periodo.")
    st.stop()

# --- Indicadores -----------------------------------------------------------------------
columnas = st.columns(min(len(visibles), 4))
for i, codigo in enumerate(visibles):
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

nota = nota_promedio([frecuencias[c] for c in visibles], destino)
st.caption(f"{FRECUENCIAS[destino]} · {desde} a {hasta}. {nota}")

# --- Pestañas --------------------------------------------------------------------------
evolucion, comparar, dispersion, tabla, series = st.tabs(
    ["Evolución", "Comparar", "Dispersión", "Datos", "Sobre las series"]
)

with evolucion:
    st.plotly_chart(graficos.lineas(datos, nombres), width="stretch")

with comparar:
    if len(visibles) < 2:
        st.info("Elige al menos dos series para compararlas en dos ejes.")
    else:
        c1, c2 = st.columns(2)
        izq = c1.selectbox("Eje izquierdo", visibles, format_func=nombres.get, key="izq")
        der = c2.selectbox(
            "Eje derecho", [c for c in visibles if c != izq], format_func=nombres.get, key="der"
        )
        st.plotly_chart(graficos.doble_eje(datos, izq, der, nombres), width="stretch")

with dispersion:
    if len(visibles) < 2:
        st.info("Elige al menos dos series para ver cómo se relacionan.")
    else:
        c1, c2, c3 = st.columns([2, 2, 1])
        x = c1.selectbox("Eje X", visibles, format_func=nombres.get, key="x")
        y = c2.selectbox("Eje Y", [c for c in visibles if c != x], format_func=nombres.get, key="y")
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
        pd.DataFrame({"codigo": visibles, "nombre": [nombres[c] for c in visibles]}).to_excel(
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
