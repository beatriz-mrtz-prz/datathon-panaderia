"""Conexión a MySQL, creación de tablas y cuatro métodos de carga."""
import tempfile
import time
from pathlib import Path

import pandas as pd

from .config import SQL, credenciales


def conectar():
    import pymysql
    return pymysql.connect(**credenciales(), charset="utf8mb4", local_infile=True)


def motor():
    import sqlalchemy as sa
    c = credenciales()
    url = sa.URL.create("mysql+pymysql", username=c["user"], password=c["password"],
                        host=c["host"], port=c["port"], database=c["database"],
                        query={"charset": "utf8mb4"})
    return sa.create_engine(url)


def leer_sql(consulta: str) -> pd.DataFrame:
    import sqlalchemy as sa
    with motor().connect() as con:
        return pd.read_sql(sa.text(consulta), con)


def ejecutar_script(con, nombre: str) -> None:
    """Ejecuta un fichero de sql/ sentencia a sentencia."""
    lineas = (SQL / nombre).read_text(encoding="utf-8").splitlines()
    texto = "\n".join(l for l in lineas if not l.strip().startswith("--"))
    cur = con.cursor()
    for sentencia in filter(None, (s.strip() for s in texto.split(";"))):
        cur.execute(sentencia)
    con.commit()


def _registros(df: pd.DataFrame) -> list[tuple]:
    d = df.copy()
    d["fecha"] = d["fecha"].dt.strftime("%Y-%m-%d")
    return list(d.astype(object).itertuples(index=False, name=None))


def _insert(df: pd.DataFrame, tabla: str) -> str:
    return (f"INSERT INTO {tabla} ({', '.join(df.columns)}) "
            f"VALUES ({', '.join(['%s'] * df.shape[1])})")


def cargar_fila_a_fila(con, df, tabla):
    sql, cur = _insert(df, tabla), con.cursor()
    for fila in _registros(df):
        cur.execute(sql, fila)
    con.commit()


def cargar_por_lotes(con, df, tabla, lote=10_000):
    sql, cur, filas = _insert(df, tabla), con.cursor(), _registros(df)
    for i in range(0, len(filas), lote):
        cur.executemany(sql, filas[i:i + lote])
    con.commit()


def cargar_to_sql(con, df, tabla, lote=5_000):
    """con no se usa: pandas necesita un motor de SQLAlchemy."""
    df.to_sql(tabla, motor(), if_exists="append", index=False, chunksize=lote, method="multi")


def cargar_infile(con, df, tabla):
    """Vuelca a un CSV temporal y deja que MySQL lo lea de una vez."""
    with tempfile.TemporaryDirectory() as carpeta:
        csv = Path(carpeta) / "carga.csv"
        df.to_csv(csv, index=False, header=False, date_format="%Y-%m-%d", lineterminator="\n")
        con.cursor().execute(
            f"LOAD DATA LOCAL INFILE '{csv.as_posix()}' INTO TABLE {tabla} CHARACTER SET utf8mb4 "
            "FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '\"' LINES TERMINATED BY '\\n' "
            f"({', '.join(df.columns)})"
        )
    con.commit()


METODOS = {
    "INSERT fila a fila": cargar_fila_a_fila,
    "executemany por lotes": cargar_por_lotes,
    "pandas to_sql": cargar_to_sql,
    "LOAD DATA INFILE": cargar_infile,
}


def benchmark(con, df: pd.DataFrame, tabla="raw_ventas", metodos=None, repeticiones=3) -> pd.DataFrame:
    """Carga la misma muestra con cada método, vaciando la tabla antes de cada intento."""
    filas = []
    for nombre, metodo in (metodos or METODOS).items():
        for _ in range(repeticiones):
            cur = con.cursor()
            cur.execute(f"DELETE FROM {tabla}")
            con.commit()
            t0 = time.perf_counter()
            metodo(con, df, tabla)
            segundos = time.perf_counter() - t0
            cur.execute(f"SELECT COUNT(*) FROM {tabla}")
            cargadas = cur.fetchone()[0]
            con.commit()
            if cargadas != len(df):
                raise RuntimeError(f"{nombre}: {cargadas} filas cargadas de {len(df)}")
            filas.append({"metodo": nombre, "segundos": segundos})
    r = pd.DataFrame(filas).groupby("metodo", as_index=False)["segundos"].median()
    r["filas_por_segundo"] = (len(df) / r["segundos"]).round().astype(int)
    return r.sort_values("segundos", ignore_index=True)


def guardar_predicciones(df: pd.DataFrame) -> int:
    """Inserta o actualiza en la tabla predicciones. Repetir la carga no duplica filas."""
    cols = ["fecha", "articulo", "tipo", "prediccion", "modelo", "version"]
    d = df[cols].assign(fecha=pd.to_datetime(df["fecha"]))
    con = conectar()
    try:
        ejecutar_script(con, "03_predicciones.sql")
        con.cursor().executemany(
            _insert(d, "predicciones") + " ON DUPLICATE KEY UPDATE prediccion = VALUES(prediccion), "
            "modelo = VALUES(modelo), version = VALUES(version), creada = CURRENT_TIMESTAMP", _registros(d))
        con.commit()
    finally:
        con.close()
    return len(d)
