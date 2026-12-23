"""Variables predictoras. Todo lo que mira a las ventas usa solo días anteriores."""
import pandas as pd

RETARDOS_DIA = [1, 2, 3, 4, 5, 6]
RETARDOS_SEMANA = [1, 2, 3, 4]

# Festivos oficiales de fecha fija (nacionales y de Andalucía). El calendario del curso no recoge
# el 28 de febrero, el 1 de mayo ni el 8 de diciembre.
FESTIVOS_OFICIALES = ["01-01", "01-06", "02-28", "05-01", "08-15", "10-12", "11-01", "12-06", "12-08", "12-25"]

GRUPOS = {
    "dias_pasados": [f"dia_{i}" for i in RETARDOS_DIA] + ["media_7"],
    "semanas_pasadas": [f"semana_{i}" for i in RETARDOS_SEMANA] + ["media_4_semanas"],
    "calendario": ["dia_semana", "fin_semana", "dia_mes", "mes"],
    "festivos": ["es_festivo", "festivo_oficial", "vispera_festivo"],
    "precio": ["precio"],
    "clima": ["tavg", "tmin", "tmax", "prcp", "wspd"],
}


def serie_completa(diarias: pd.DataFrame, articulo: int) -> pd.DataFrame:
    """Una fila por día natural. Un día sin registro es un día con cero ventas."""
    d = diarias[diarias["articulo"] == articulo].set_index("fecha").sort_index()
    fin = diarias["fecha"].max()
    s = d[["cantidad", "precio"]].reindex(pd.date_range(d.index.min(), fin, name="fecha"))
    s["cantidad"] = s["cantidad"].fillna(0.0)
    s["precio"] = s["precio"].ffill()
    return s


def crear_variables(diarias, articulo, calendario, clima=None) -> pd.DataFrame:
    """Calcula los retardos sobre la serie entera, antes de separar train y test."""
    s = serie_completa(diarias, articulo)
    y = s["cantidad"]
    for i in RETARDOS_DIA:
        s[f"dia_{i}"] = y.shift(i)
    for i in RETARDOS_SEMANA:
        s[f"semana_{i}"] = y.shift(7 * i)
    s["media_7"] = y.shift(1).rolling(7).mean()
    s["media_4_semanas"] = s[[f"semana_{i}" for i in RETARDOS_SEMANA]].mean(axis=1, skipna=False)

    s["dia_semana"] = s.index.dayofweek
    s["fin_semana"] = (s.index.dayofweek >= 5).astype(int)
    s["dia_mes"] = s.index.day
    s["mes"] = s.index.month
    festivos = pd.DatetimeIndex(calendario["fecha"])
    s["es_festivo"] = s.index.isin(festivos).astype(int)
    manana = s.index + pd.Timedelta(days=1)
    s["festivo_oficial"] = s.index.strftime("%m-%d").isin(FESTIVOS_OFICIALES).astype(int)
    s["vispera_festivo"] = (manana.isin(festivos)
                            | manana.strftime("%m-%d").isin(FESTIVOS_OFICIALES)).astype(int)

    if clima is not None:
        s = s.join(clima.set_index("fecha")[GRUPOS["clima"]])
    # Los primeros 28 días no tienen historial completo
    return s.iloc[28:]


def variables_siguiente(diarias, articulo, calendario) -> pd.DataFrame:
    """Una sola fila: las variables del día siguiente al último con ventas."""
    manana = diarias["fecha"].max() + pd.Timedelta(days=1)
    fila = pd.DataFrame({"fecha": [manana], "articulo": [articulo], "cantidad": [0.0], "precio": [float("nan")]})
    base = pd.concat([diarias[["fecha", "articulo", "cantidad", "precio"]], fila], ignore_index=True)
    return crear_variables(base, articulo, calendario).tail(1).drop(columns="cantidad")


def columnas(tabla: pd.DataFrame, sin_grupo: str | None = None) -> list[str]:
    return [c for g, cs in GRUPOS.items() if g != sin_grupo for c in cs if c in tabla.columns]
