import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from scipy.stats import ttest_ind

# ==================================================
# 1. CONFIGURACIÓN GENERAL
# ==================================================

st.set_page_config(
    page_title="Calidad del Aire en Colombia",
    page_icon="🌎",
    layout="wide"
)

st.title("🌎 Calidad del Aire en Colombia")
st.subheader("Análisis exploratorio de datos - Promedio anual")

st.markdown("""
Este dashboard presenta un análisis de los indicadores de calidad
del aire en Colombia, utilizando información suministrada por el IDEAM.

El objetivo es explorar los contaminantes atmosféricos, comparar
resultados entre autoridades ambientales e identificar patrones
en los registros anuales.
""")

st.caption("Fuente: IDEAM - Datos Abiertos de Colombia")

# ==================================================
# 2. CARGA DE DATOS
# ==================================================

@st.cache_data(ttl=3600)
def cargar_datos():

    url = (
        "https://www.datos.gov.co/resource/"
        "kekd-7v7h.csv?$limit=50000"
    )

    datos = pd.read_csv(url)

    # Limpiar nombres de columnas
    datos.columns = datos.columns.str.strip().str.lower()

    # Convertir variables numéricas
    columnas_numericas = [
        "promedio",
        "a_o",
        "latitud",
        "longitud",
        "no_de_datos",
        "id_estacion"
    ]

    for columna in columnas_numericas:
        if columna in datos.columns:
            datos[columna] = pd.to_numeric(
                datos[columna], errors="coerce"
            )

    # Eliminar registros sin promedio
    datos = datos.dropna(subset=["promedio"])

    # Limpiar variables categóricas
    for columna in [
        "variable",
        "autoridad_ambiental",
        "estaci_n",
        "unidades"
    ]:
        if columna in datos.columns:
            datos[columna] = datos[columna].astype("string").str.strip()

    return datos


try:
    df = cargar_datos()

except Exception as error:
    st.error(f"No fue posible cargar los datos: {error}")
    st.stop()

if df.empty:
    st.error("El dataset no contiene registros disponibles.")
    st.stop()

# Comprobar columnas necesarias
columnas_requeridas = [
    "variable",
    "autoridad_ambiental",
    "estaci_n",
    "a_o",
    "promedio"
]

faltantes = [
    c for c in columnas_requeridas if c not in df.columns
]

if faltantes:
    st.error(f"Faltan columnas necesarias: {faltantes}")
    st.stop()

# ==================================================
# 3. SIDEBAR - FILTROS INTERACTIVOS
# ==================================================

st.sidebar.title("⚙️ Filtros del análisis")

st.sidebar.subheader("Contaminante o variable")

variables = sorted(
    df["variable"].dropna().unique().tolist()
)

variable_seleccionada = st.sidebar.selectbox(
    "Selecciona una variable:",
    variables
)

# Filtrar por variable
df_variable = df[
    df["variable"] == variable_seleccionada
].copy()

# Filtro de año
anios = sorted(
    df_variable["a_o"].dropna().unique().tolist()
)

if not anios:
    st.error("No existen años disponibles para esta variable.")
    st.stop()

anio_seleccionado = st.sidebar.selectbox(
    "Selecciona el año:",
    anios,
    index=len(anios) - 1,
    format_func=lambda x: str(int(x))
)

# Filtro de autoridad ambiental
autoridades = sorted(
    df_variable["autoridad_ambiental"]
    .dropna()
    .unique()
    .tolist()
)

autoridades_seleccionadas = st.sidebar.multiselect(
    "Selecciona las autoridades ambientales:",
    autoridades,
    default=autoridades
)

# Filtro numérico
valores = df_variable["promedio"].dropna()

if valores.empty:
    st.error("No existen valores numéricos disponibles.")
    st.stop()

valor_min = float(valores.min())
valor_max = float(valores.max())

if valor_min < valor_max:

    rango = st.sidebar.slider(
        "Rango del promedio anual:",
        min_value=valor_min,
        max_value=valor_max,
        value=(valor_min, valor_max)
    )

else:
    rango = (valor_min, valor_max)

    st.sidebar.info(
        "La variable seleccionada tiene un único valor."
    )

# ==================================================
# 4. APLICAR FILTROS
# ==================================================

df_filtrado = df_variable[
    (df_variable["a_o"] == anio_seleccionado)
    &
    (df_variable["autoridad_ambiental"].isin(
        autoridades_seleccionadas
    ))
    &
    (df_variable["promedio"].between(
        rango[0], rango[1]
    ))
].copy()

if df_filtrado.empty:

    st.warning(
        "No existen registros con los filtros seleccionados."
    )

    st.stop()

# ==================================================
# 5. EXPLORACIÓN DE DATOS
# ==================================================

st.header("1. Exploración de datos")

st.write(
    f"Resultados de {variable_seleccionada} "
    f"durante el año {int(anio_seleccionado)}."
)

media = df_filtrado["promedio"].mean()

desviacion = df_filtrado["promedio"].std()

conteo = len(df_filtrado)

# Métricas
col1, col2, col3 = st.columns(3)

col1.metric(
    "Promedio general",
    f"{media:,.2f}"
)

col2.metric(
    "Desviación estándar",
    f"{desviacion:,.2f}"
    if pd.notna(desviacion) else "No disponible"
)

col3.metric(
    "Total de registros",
    f"{conteo:,}"
)

st.subheader("Tabla de datos filtrados")

st.dataframe(
    df_filtrado,
    use_container_width=True,
    hide_index=True
)

# ==================================================
# 6. VISUALIZACIONES
# ==================================================

st.header("2. Visualizaciones")

# --------------------------------------------------
# GRÁFICO 1 - DISTRIBUCIÓN
# --------------------------------------------------

st.subheader("Gráfico 1. Distribución del promedio anual")

fig1, ax1 = plt.subplots(figsize=(10, 4))

sns.histplot(
    data=df_filtrado,
    x="promedio",
    kde=True,
    ax=ax1
)

ax1.set_title(
    f"Distribución de {variable_seleccionada}"
)

ax1.set_xlabel("Promedio anual")
ax1.set_ylabel("Frecuencia")

st.pyplot(fig1)
plt.close(fig1)

# --------------------------------------------------
# GRÁFICO 2 - COMPARACIÓN POR AUTORIDAD
# --------------------------------------------------

st.subheader("Gráfico 2. Comparación por autoridad ambiental")

fig2, ax2 = plt.subplots(figsize=(11, 5))

sns.boxplot(
    data=df_filtrado,
    x="autoridad_ambiental",
    y="promedio",
    ax=ax2
)

ax2.set_title(
    "Distribución del promedio por autoridad ambiental"
)

ax2.set_xlabel("Autoridad ambiental")
ax2.set_ylabel("Promedio anual")

ax2.tick_params(
    axis="x",
    rotation=75
)

fig2.tight_layout()

st.pyplot(fig2)
plt.close(fig2)

# --------------------------------------------------
# GRÁFICO 3 - PROMEDIO POR AUTORIDAD
# --------------------------------------------------

st.subheader("Gráfico 3. Promedio por autoridad ambiental")

promedios = (
    df_filtrado
    .groupby("autoridad_ambiental")["promedio"]
    .mean()
    .reset_index()
    .sort_values("promedio", ascending=False)
)

fig3, ax3 = plt.subplots(figsize=(11, 5))

sns.barplot(
    data=promedios,
    x="autoridad_ambiental",
    y="promedio",
    ax=ax3
)

ax3.set_title(
    "Promedio anual por autoridad ambiental"
)

ax3.set_xlabel("Autoridad ambiental")
ax3.set_ylabel("Promedio anual")

ax3.tick_params(
    axis="x",
    rotation=75
)

fig3.tight_layout()

st.pyplot(fig3)
plt.close(fig3)

# ==================================================
# 7. VALIDACIÓN ESTADÍSTICA
# ==================================================

st.header("3. Validación estadística")

st.write("""
Se utiliza una prueba t de Welch para comparar los promedios
anuales registrados por dos autoridades ambientales.

La prueba permite evaluar si existe evidencia de una diferencia
entre los promedios de ambos grupos.
""")

# Usar todos los registros del contaminante y año,
# sin aplicar el rango del promedio, para la comparación.
df_prueba = df_variable[
    df_variable["a_o"] == anio_seleccionado
].copy()

grupos = sorted(
    df_prueba["autoridad_ambiental"]
    .dropna()
    .unique()
    .tolist()
)

if len(grupos) >= 2:

    grupo1 = st.selectbox(
        "Primera autoridad ambiental:",
        grupos,
        key="grupo1"
    )

    grupos2 = [g for g in grupos if g != grupo1]

    grupo2 = st.selectbox(
        "Segunda autoridad ambiental:",
        grupos2,
        key="grupo2"
    )

    datos1 = df_prueba.loc[
        df_prueba["autoridad_ambiental"] == grupo1,
        "promedio"
    ].dropna()

    datos2 = df_prueba.loc[
        df_prueba["autoridad_ambiental"] == grupo2,
        "promedio"
    ].dropna()

    if len(datos1) >= 2 and len(datos2) >= 2:

        estadistico, p_valor = ttest_ind(
            datos1,
            datos2,
            equal_var=False
        )

        st.metric(
            "Valor p de la prueba",
            f"{p_valor:.5f}"
        )

        st.write(
            f"Registros de {grupo1}: {len(datos1)}"
        )

        st.write(
            f"Registros de {grupo2}: {len(datos2)}"
        )

        if p_valor < 0.05:

            st.success("""
            **Interpretación:** Los resultados muestran evidencia
            estadística de que los promedios de las dos autoridades
            ambientales son diferentes.
            """)

        else:

            st.info("""
            **Interpretación:** Los resultados no muestran evidencia
            estadística suficiente para afirmar que los promedios
            de las dos autoridades ambientales sean diferentes.
            """)

        st.caption(
            "Nivel de significancia utilizado: 5 %. "
            "La prueba compara promedios y no demuestra causalidad."
        )

    else:

        st.warning(
            "Cada autoridad debe tener al menos dos registros "
            "para realizar la prueba."
        )

else:

    st.warning(
        "Se necesitan al menos dos autoridades ambientales "
        "para realizar la comparación."
    )

# ==================================================
# 8. HALLAZGOS Y CONCLUSIONES
# ==================================================

st.header("4. Hallazgos y conclusiones")

st.subheader("Interpretación de los resultados")

st.markdown(
    f"""
    El análisis de calidad del aire para la variable
    **{variable_seleccionada}**, durante el año
    **{int(anio_seleccionado)}**, permite identificar
    el comportamiento de los registros disponibles.

    - **Promedio general:** {media:,.2f}.
    - **Desviación estándar:** {desviacion:,.2f}
      {"" if pd.notna(desviacion) else "(no disponible)"}.
    - **Registros analizados:** {conteo:,}.
    - **Autoridades ambientales seleccionadas:**
      {len(autoridades_seleccionadas)}.

    Los gráficos permiten observar la distribución de los valores,
    comparar los resultados entre autoridades ambientales e
    identificar diferencias en los registros.

    Esta información facilita la comprensión de los indicadores
    ambientales y puede servir como apoyo para el seguimiento
    de la calidad del aire en Colombia.
    """
)

if not promedios.empty:

    mayor = promedios.iloc[0]

    st.info(
        f"La autoridad ambiental con el mayor promedio observado "
        f"en los filtros seleccionados es "
        f"**{mayor['autoridad_ambiental']}**, con un valor de "
        f"**{mayor['promedio']:.2f}**."
    )

st.subheader("Fuente de información")

st.markdown(
    "[IDEAM - Calidad del Aire en Colombia (Promedio Anual)]"
    "(https://www.datos.gov.co/d/kekd-7v7h)"
)

st.caption(
    "Proyecto académico | Análisis exploratorio de datos | Streamlit"
)
