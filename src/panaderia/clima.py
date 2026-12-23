"""Datos meteorológicos diarios de Meteostat, con copia local en data/clima.csv."""
import pandas as pd

from .config import DATOS, TIENDA

COLUMNAS = ["tavg", "tmin", "tmax", "prcp", "wspd"]


def cargar_clima(inicio, fin) -> pd.DataFrame | None:
    """Devuelve el clima por fecha, o None si no hay copia local ni conexión."""
    copia = DATOS / "clima.csv"
    if copia.exists():
        return pd.read_csv(copia, parse_dates=["fecha"])
    try:
        from meteostat import Daily, Point
        df = Daily(Point(*TIENDA), pd.Timestamp(inicio).to_pydatetime(),
                   pd.Timestamp(fin).to_pydatetime()).fetch()
        if df.empty:
            raise ValueError("Meteostat no ha devuelto datos")
    except Exception as error:
        print(f"Sin datos de clima ({type(error).__name__}: {error})")
        return None
    df = df[COLUMNAS].rename_axis("fecha").reset_index()
    df.to_csv(copia, index=False)
    return df
