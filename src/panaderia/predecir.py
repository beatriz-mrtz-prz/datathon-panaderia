"""Pide a la API la predicción del día siguiente y la guarda en MySQL: python -m panaderia.predecir"""
import pandas as pd
import requests

from .config import API_URL
from .db import guardar_predicciones


def predecir(url: str = API_URL, articulos: list[int] | None = None) -> pd.DataFrame:
    if articulos is None:
        r = requests.get(f"{url}/articulos", timeout=30)
        r.raise_for_status()
        articulos = r.json()
    r = requests.post(f"{url}/predicciones", json={"articulos": articulos}, timeout=120)
    r.raise_for_status()
    df = pd.DataFrame(r.json()).assign(tipo="produccion")
    guardar_predicciones(df)
    return df


if __name__ == "__main__":
    resultado = predecir()
    print(resultado.to_string(index=False))
    print(f"{len(resultado)} predicciones guardadas en MySQL")
