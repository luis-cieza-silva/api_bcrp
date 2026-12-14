# Decisiones

## 2026-12-11: el repo pasa a ser un tablero sobre perudatos.bcrp

- La descarga de la API del BCRP se movió a `perudatos.bcrp` (luis-cieza-silva/perudatos#32). Este repo queda como tablero de Streamlit que la importa.
- `metadata.csv` (411 series, solo anuales y trimestrales) se reemplaza por el catálogo completo de Datero: 17 157 series. Se borró el scraper propio (`metadata.py`, `master_categorias_urls.csv`); el catálogo se regenera con `scripts/actualizar_catalogo.py`.
- Gráficos con Plotly. Despliegue previsto en Streamlit Community Cloud.
- Los cambios de los issues #8 a #12 van en una sola PR: el catálogo, la limpieza, el tablero y el README dependen unos de otros y no se pueden probar por separado.
- Depende de `perudatos>=0.3` desde PyPI (publicado el 2026-12-11 con el módulo `perudatos.bcrp`).
- La variación interanual compara por fecha (el mismo periodo del año anterior), no por posición, para no comparar con otro año si faltan periodos. En series diarias usa el último dato disponible hasta la misma fecha del año anterior.

## 2026-12-14: panel de series más simple (issue #17)

- Las series se agregan desde un diálogo con buscador y tabla, no desde un multiselect que solo cargaba 400 series.
- Se quitó la transformación (variaciones %, índice y promedio móvil). Se aplicaba a todas las series por igual, y muchas no la admiten: la variación % de una serie que ya es una variación o una tasa no tiene interpretación. El catálogo no trae la unidad de cada serie, así que no se puede decidir automáticamente cuáles la admiten.
- Se quitó "Cómo agrupar". Las series más frecuentes que la elegida siempre se convierten con el promedio del periodo. La suma solo servía para flujos diarios, que casi no hay en el BCRP, y el último valor confundía.
- La frecuencia ya no se limita a la de la serie menos frecuente. Se puede elegir cualquiera, y las series que no se publican con ella quedan en gris en la barra lateral, con la explicación, y no se dibujan.
