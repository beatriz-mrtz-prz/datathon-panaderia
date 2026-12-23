"""Lectura de los Excel y construcción de la tabla diaria."""
import pandas as pd

from .config import DATOS, INICIO_ESTUDIO


def leer_ventas(motor: str = "calamine") -> pd.DataFrame:
    df = pd.read_excel(DATOS / "ArticulosPanaderia.xlsx", engine=motor)
    df.columns = ["familia", "tipo", "fecha", "hora", "articulo", "cantidad", "precio", "importe"]
    return df


def leer_pedidos(motor: str = "calamine") -> pd.DataFrame:
    df = pd.read_excel(DATOS / "CantidadPedida.xlsx", engine=motor)
    df.columns = ["familia", "tipo", "fecha", "articulo", "cantidad", "precio", "importe"]
    return df


def leer_calendario(motor: str = "calamine") -> pd.DataFrame:
    """Une en una fila los días con dos festivos; si no, el JOIN duplicaría ventas."""
    df = pd.read_excel(DATOS / "Calendario.xlsx", engine=motor)
    df.columns = ["fecha", "festivo"]
    return df.groupby("fecha", as_index=False)["festivo"].agg(" / ".join)


def ventas_diarias(ventas: pd.DataFrame, calendario: pd.DataFrame) -> pd.DataFrame:
    """Equivalente en pandas de sql/02_analitica.sql, para trabajar sin MySQL."""
    v = ventas[(ventas["tipo"] == "VENTA") & (ventas["fecha"] >= INICIO_ESTUDIO)]
    top = v.groupby(["familia", "articulo"], as_index=False)["importe"].sum()
    top["orden_articulo_familia"] = (
        top.groupby("familia")["importe"].rank(ascending=False, method="first").astype(int)
    )
    top = top.loc[top["orden_articulo_familia"] <= 5, ["articulo", "orden_articulo_familia"]]
    d = (
        v.merge(top, on="articulo")
        .groupby(["familia", "articulo", "fecha", "orden_articulo_familia"], as_index=False)
        .agg(cantidad=("cantidad", "sum"), importe=("importe", "sum"))
    )
    d["precio"] = d["importe"] / d["cantidad"]
    d = d.merge(calendario, on="fecha", how="left")
    return d.sort_values(["articulo", "fecha"], ignore_index=True)


def cargar_ventas_diarias() -> pd.DataFrame:
    """Lee la tabla diaria de MySQL; si no está disponible, la calcula desde los Excel."""
    try:
        from .db import leer_sql
        df = leer_sql("SELECT * FROM ventas_diarias ORDER BY articulo, fecha")
        df["fecha"] = pd.to_datetime(df["fecha"])
        print("Origen: MySQL")
        return df
    except Exception as error:
        print(f"MySQL no disponible ({type(error).__name__}). Origen: ficheros Excel")
        return ventas_diarias(leer_ventas(), leer_calendario())


def cargar_calendario() -> pd.DataFrame:
    """Lee los festivos de MySQL; si no está disponible, del Excel."""
    try:
        from .db import leer_sql
        df = leer_sql("SELECT fecha, festivo FROM raw_calendario")
        df["fecha"] = pd.to_datetime(df["fecha"])
        return df
    except Exception:
        return leer_calendario()
