"""API REST de predicción: uvicorn panaderia.api:app

Documentación interactiva en /docs.
"""
from datetime import date

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from . import datos, modelo, registro, variables

app = FastAPI(title="Panadería Salvador", description="Unidades que se venderán el día siguiente", version="1.0.0")


class Peticion(BaseModel):
    articulos: list[int] = Field(min_length=1, max_length=50, examples=[[3960, 900]])


class Prediccion(BaseModel):
    fecha: date
    articulo: int
    prediccion: float
    modelo: str
    version: int


@app.get("/salud")
def salud() -> dict:
    return {"estado": "ok"}


@app.get("/articulos")
def articulos() -> list[int]:
    """Artículos con datos de ventas."""
    return sorted(int(a) for a in datos.cargar_ventas_diarias()["articulo"].unique())


@app.post("/predicciones")
def predecir(peticion: Peticion) -> list[Prediccion]:
    """Predice el día siguiente al último con ventas registradas."""
    diarias, calendario = datos.cargar_ventas_diarias(), datos.cargar_calendario()
    conocidos = set(diarias["articulo"])
    respuesta = []
    for articulo in dict.fromkeys(peticion.articulos):
        if articulo not in conocidos:
            raise HTTPException(404, f"El artículo {articulo} no existe o no está entre los predichos")
        try:
            m = registro.en_produccion(articulo)
        except LookupError as error:
            raise HTTPException(503, str(error)) from error
        X = variables.variables_siguiente(diarias, articulo, calendario)
        valor = modelo.predecir(m["modelo"], X[variables.columnas(X)].astype(float))[0]
        respuesta.append(Prediccion(fecha=X.index[0].date(), articulo=articulo, prediccion=round(float(valor), 1),
                                    modelo=m["nombre"], version=m["version"]))
    return respuesta
