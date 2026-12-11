# Decisiones

## 2026-12-11: el repo pasa a ser un tablero sobre perudatos.bcrp

- La descarga de la API del BCRP se movió a `perudatos.bcrp` (luis-cieza-silva/perudatos#32). Este repo queda como tablero de Streamlit que la importa.
- `metadata.csv` (411 series, solo anuales y trimestrales) se reemplaza por el catálogo completo de Datero: 17 157 series. Se borró el scraper propio (`metadata.py`, `master_categorias_urls.csv`); el catálogo se regenera con `scripts/actualizar_catalogo.py`.
- Gráficos con Plotly. Despliegue previsto en Streamlit Community Cloud.
- Los cambios de los issues #8 a #12 van en una sola PR: el catálogo, la limpieza, el tablero y el README dependen unos de otros y no se pueden probar por separado.
- Mientras `perudatos.bcrp` no esté en PyPI, `pyproject.toml` usa la copia local `../perudatos` (y la CI clona perudatos al lado). Al publicarse, se cambia a `perudatos>=0.3` y se quita ese paso de la CI. Sin eso no se puede desplegar en Community Cloud.
- La variación interanual compara por fecha (el mismo periodo del año anterior), no por posición, para no comparar con otro año si faltan periodos. En series diarias usa el último dato disponible hasta la misma fecha del año anterior.
