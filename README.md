# Dashboard de anexos · Fracción carbonácea del PM en Colombia

Aplicación de Streamlit con una pantalla interactiva por cada notebook de análisis (01–09) de
`notebooks/`. La app **no recalcula los análisis**: muestra los archivos compactos de
`datos\`, que genera el notebook `00_preparar_dashboard.ipynb` a partir de las salidas de los
notebooks 01–09 (`datos/PMCF_analisis`).

## Flujo de trabajo

1. Ejecutar los notebooks 01–09 (ya generan `PMCF_analisis\datos`, `tablas`, `capas`, `a12` y `trayectorias`).
2. Ejecutar `notebooks/00_preparar_dashboard.ipynb` completo, celda por celda (≈ 2–3 min). Escribe `datos\` (≈ 45 MB).
3. Lanzar la app desde esta carpeta, en PowerShell:

```
python -m streamlit run app.py
```

Si falta algún paquete: el mismo Python con `-m pip install -r requirements.txt`.

## Celdas de `00_preparar_dashboard.ipynb`

| Celda | Qué hace | Insumos (notebook) | Salidas en `datos\` |
|---|---|---|---|
| 1 | Rutas, diccionarios (nombres, temporada de quema feb–mar, áreas urbanas para EDGAR) y funciones de lectura y guardado | — | — |
| 2 | Tabla de estaciones: las 15 con PMCF y todas las de PM2.5 de SIATA, RMCAB y CVC (53), con coordenadas (también EPSG:9377) | `capas\estaciones_bc.parquet`, `PM25_*.csv`, `Estaciones_2021_2025_MED.csv`, `estacion_coor.csv` (01, 08) | `estaciones.csv` |
| 3 | Series de superficie: base consolidada + PM2.5 de las demás estaciones (sin negativos; 2025 de SIATA crudo), BC_bio y BC_comb en Bogotá y Cali–Yumbo, promedios diarios con validez (≥ 16 h) | `series_horarias_PMCF.parquet`, `PM25_*.csv`, `PM25_2025.csv` (01) | `horario.parquet`, `diario.parquet` |
| 4 | CAMS: climatología trimestral, promedio mensual por celda, serie diaria de la celda de cada estación y tabla de correlaciones | `CAMS_climatologia_trimestral.nc`, `data\CAMS\*.nc`, `R_CAMS_vs_superficie.xlsx` (03) | `cams_*.parquet`, `cams_correlaciones.csv` |
| 5 | ERA5 en malla: promedio mensual de BLH, T, HR, VV y RS, y precipitación acumulada del mes | `ERA5_Unificados\*.nc` (07) | `era5_mensual.parquet` |
| 6 | EDGAR por año (densidad 2018–2022), totales de Colombia y densidad en 10 áreas urbanas (bloque 3 × 3); límites de países y cuencas | `data\EDGAR\*.txt`, `countries.json`, HydroSHEDS (04) | `edgar_malla.parquet`, `edgar_anual.csv`, `edgar_ciudades.csv`, `fronteras.geojson`, `cuencas.geojson` |
| 7 | Focos VIIRS: serie mensual por cuenca y malla mensual de 0,25° | `focos_mensuales_cuencas.parquet`, `fire_archive_J1V-C2_726180.csv` (06) | `focos_mensuales.parquet`, `focos_malla.parquet` |
| 8 | Retrotrayectorias: CWT por mes simulado y por mes del año (todos los años), resumen por cuenca, muestra cada 6 h y perfiles | `trayectorias\tray_*.parquet` (06) | `cwt.parquet`, `cwt_mes_del_anio.parquet`, `tray_*.parquet`, `tray_resumen.csv`, `regional_meses_seleccionados.csv` |
| 9 | Meteorología: ERA5 y SISAIRE diarios, ERA5 horario en los receptores, Spearman y disponibilidad | `ERA5_diario_estaciones.parquet`, `SISAIRE_meteo_diario.parquet`, `era5_receptores_horario.parquet`, `R_relacion_temporal_meteorologia.xlsx` (07) | `era5_diario.parquet`, `sisaire_diario.parquet`, `era5_receptores.parquet`, `temporal_*.csv` |
| 10 | Relación espacial: variables del entorno, medianas, Spearman y vías OSM / coberturas CORINE (7 grupos) a 1 km | `a11_variables_zona.parquet`, `medianas_PMCF_2022_2025.parquet`, `R_relacion_espacial.xlsx`, `capas\*_vias`, `*_clc` (08) | `entorno_*.parquet/geojson`, `medianas.parquet`, `espacial_spearman.csv` |
| 11 | Exposición: malla de 250 m con P, IEL y quintiles; AHP y tablas de población | `a12\malla_indice.parquet`, `ahp_config.json`, `R_*` (09) | `exposicion_malla.parquet`, `ahp_*`, `iel_*`, `poblacion_*.csv`, `coberturas_clc.csv` |
| 12 | Inventario de `datos\` con tamaños | — | — |

Para agregar retrotrayectorias de otros meses (pantalla 06): simular el mes con HYSPLIT (notebook 06), guardar
`trayectorias\tray_<receptor>_<AAAAMM>.parquet` y volver a correr la celda 8.

## Estructura de la app

```
dashboard/
├── app.py                     navegación (st.navigation)
├── requirements.txt
├── utils/
│   ├── estilo.py              diccionarios, coma decimal, colores, criterios (Bogotá ≥ 2022, confinamiento, temporadas)
│   ├── datos.py               lectura en caché y reglas (filtrar, a_mensual, serie_pm_de)
│   ├── mapas.py               mapas lon/lat sin teselas (mallas, fronteras, cuencas, estaciones)
│   ├── temporal.py            mapas de CAMS, ERA5 y FIRMS por mes, temporada de un año y temporada acumulada
│   └── filtros.py             selector matrices → estaciones
├── paginas/
│   ├── inicio.py              mapa de estaciones e índice
│   ├── n01_cobertura.py       Tabla A1, cobertura anual y mensual
│   ├── n02_resumen.py         mediana (P25–P75), media ± DE, cajas
│   ├── n03_cams.py            CAMS, ERA5 y FIRMS por mes y temporada; contraste con mediciones
│   ├── n04_edgar.py           densidad BC/OC/OC-BC por año, totales anuales, 10 áreas urbanas
│   ├── n05_urbana.py          variación histórica, ciclos anual/semanal/diario, OC/EC, ΔC
│   ├── n06_regional.py        meses seleccionados, focos, retrotrayectorias, CWT (mes del año), perfiles
│   ├── n07_temporal.py        matriz de Spearman, dispersión interactiva, ciclo de la BLH
│   ├── n08_espacial.py        dispersión con el entorno, tabla del documento, entorno de 1 km
│   └── n09_exposicion.py      mapa del IEL, población por nivel, AHP, zona de influencia vial
└── datos/                     salidas de 00_preparar_dashboard
```

## Criterios aplicados (como en los notebooks)

- Día válido: ≥ 16 h con dato. Mes válido: ≥ 65 % de días válidos.
- Bogotá: periodo validado desde 2022-01-01 (la cobertura muestra también el indicativo).
- PM2.5 recortado al periodo con BC de cada estación; Celsia usa el PM2.5 de Acopi.
- Confinamiento excluido de los ciclos: 2020-03-25 a 2020-08-31.
- Temporada de quema: febrero–marzo.
- Coma decimal y punto de miles en tablas, ejes y textos emergentes.
- Exposición: escala de verde (bajo) a rojo (alto).

Estos criterios son opciones en el panel lateral de cada pantalla, activadas por defecto.

## Publicar en Streamlit Cloud

Subir esta carpeta (con `datos\`) a un repositorio de GitHub y crear la app en share.streamlit.io con
`app.py` como archivo principal. Antes, confirmar que SIATA, RMCAB y CVC permiten redistribuir las series.
