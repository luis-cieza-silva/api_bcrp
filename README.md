# Tablero de series del BCRP

Tablero en Streamlit para mirar, transformar y cruzar las series estadísticas del Banco Central de Reserva del Perú (BCRP). Los datos se consultan en vivo a la API del BCRP con [perudatos](https://github.com/luis-cieza-silva/perudatos).

**Pruébalo en línea:** https://bcrpapi-ds.streamlit.app

![Evolución de la inflación y la tasa de referencia](images/evolucion.jpg)

> **Cambio importante.** Este repositorio antes tenía la función `obtener_dataframe_bcrp` para descargar datos de la API del BCRP. Esa función ahora vive, mejorada, en el paquete **perudatos** (`perudatos.bcrp`). Aquí queda solo el tablero.
>
> - **¿Quieres usar la API desde Python?** Ve a [perudatos](https://github.com/luis-cieza-silva/perudatos) y su [guía del módulo BCRP](https://github.com/luis-cieza-silva/perudatos/blob/main/guia/bcrp.md).
> - **¿Buscas el código de una serie?** Usa [Datero](https://datero-hub.com), que tiene un buscador de series.

## Qué puedes hacer

- **Elegir series** de un catálogo de 17 157 series (anuales, trimestrales, mensuales y diarias), con búsqueda por texto y filtros por categoría, periodicidad y subcategoría. También puedes escribir códigos a mano.
- **Cruzar periodicidades.** Si eliges una serie diaria y una mensual, el tablero las lleva a la misma frecuencia con el promedio, el último valor o la suma de cada periodo.
- **Transformar:** nivel, variación % respecto al periodo anterior, variación % interanual, índice (primer periodo = 100) o promedio móvil.
- **Ver** la evolución con selector de rango, dos series en ejes distintos y la dispersión entre dos series con su correlación y recta de tendencia.
- **Descargar** en CSV o Excel lo que estás viendo, ya transformado.

![Dispersión entre dos series con correlación](images/dispersion.jpg)

## Cómo correrlo

Requisitos: [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/luis-cieza-silva/api_bcrp.git
cd api_bcrp
uv run streamlit run app.py
```

Se abre en `http://127.0.0.1:8501`. En Brave, si entras por `http://localhost:8501` la página puede quedarse cargando: los Shields cortan la conexión en vivo de Streamlit. Usa `127.0.0.1` o apaga los Shields para ese sitio.

## Cómo funciona

```
app.py                  # la página: barra lateral, indicadores y pestañas
tablero/
├── catalogo.py         # carga y búsqueda del catálogo de series
├── datos.py            # descarga con perudatos.bcrp, una consulta por periodicidad
├── transformar.py      # cambio de frecuencia y transformaciones (funciones puras)
└── graficos.py         # gráficos de Plotly
datos/catalogo_bcrp.csv # catálogo de series (código, nombre, grupo, categoría, fechas)
scripts/actualizar_catalogo.py
```

1. El catálogo (`datos/catalogo_bcrp.csv`) solo sirve para elegir series. Sale del catálogo que mantiene Datero y se regenera con `scripts/actualizar_catalogo.py`.
2. Al elegir series, `perudatos.bcrp.read()` las descarga de la API del BCRP. Las series de distinta periodicidad se piden por separado, porque el BCRP no las devuelve juntas.
3. `tablero/transformar.py` las lleva a una frecuencia común, aplica la transformación y el resultado se grafica.

Las descargas se guardan en memoria por 6 horas para no repetir consultas.

## Desarrollo

```bash
uv run pytest
uv run ruff check . && uv run ruff format --check .
```

## Licencia

MIT.

## Autor

Luis Cieza Silva · [GitHub](https://github.com/luis-cieza-silva)
