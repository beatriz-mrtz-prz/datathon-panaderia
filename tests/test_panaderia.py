"""Pruebas con datos inventados: no necesitan MySQL, MLflow ni los Excel."""
import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from panaderia import api, datos, modelo, registro, variables

CALENDARIO = pd.DataFrame({"fecha": pd.to_datetime(["2023-01-06"]), "festivo": ["Reyes"]})


@pytest.fixture
def diarias():
    fechas = pd.date_range("2022-12-01", "2023-03-31")
    return pd.DataFrame({"fecha": fechas, "articulo": 1, "precio": 2.0,
                         "cantidad": np.arange(len(fechas), dtype=float) + 10})


def test_dia_sin_registro_es_cero(diarias):
    s = variables.serie_completa(diarias.drop(index=50), 1)
    assert len(s) == len(diarias) and s["cantidad"].iloc[50] == 0


def test_las_variables_no_usan_la_venta_del_propio_dia(diarias):
    antes = variables.crear_variables(diarias, 1, CALENDARIO)
    diarias.loc[diarias.index[-1], "cantidad"] = 9999
    despues = variables.crear_variables(diarias, 1, CALENDARIO)
    cols = variables.columnas(antes)
    pd.testing.assert_frame_equal(antes[cols], despues[cols])


def test_variables_del_dia_siguiente(diarias):
    x = variables.variables_siguiente(diarias, 1, CALENDARIO)
    assert x.index[0] == pd.Timestamp("2023-04-01")
    assert x["dia_1"].iloc[0] == diarias["cantidad"].iloc[-1]
    assert x["semana_1"].iloc[0] == diarias["cantidad"].iloc[-7]
    assert not x[variables.columnas(x)].isna().any(axis=None)


def test_referencia_y_predicciones_no_negativas():
    x = pd.DataFrame({"media_4_semanas": [5.0, -3.0]})
    assert modelo.predecir(modelo.crear("Media 4 semanas", []).fit(x), x).tolist() == [5.0, 0.0]


@pytest.fixture
def cliente(monkeypatch, diarias):
    monkeypatch.setattr(datos, "cargar_ventas_diarias", lambda: diarias)
    monkeypatch.setattr(datos, "cargar_calendario", lambda: CALENDARIO)
    monkeypatch.setattr(registro, "en_produccion", lambda a: {
        "modelo": modelo.Referencia("dia_1"), "nombre": "Prueba", "version": 1})
    return TestClient(api.app)


def test_api_predice(cliente, diarias):
    r = cliente.post("/predicciones", json={"articulos": [1]})
    assert r.status_code == 200
    assert r.json() == [{"fecha": "2023-04-01", "articulo": 1, "prediccion": diarias["cantidad"].iloc[-1],
                         "modelo": "Prueba", "version": 1}]


def test_api_rechaza_peticiones_incorrectas(cliente):
    assert cliente.post("/predicciones", json={"articulos": [999]}).status_code == 404
    assert cliente.post("/predicciones", json={"articulos": []}).status_code == 422


def test_api_avisa_si_falta_el_modelo(cliente, monkeypatch):
    def sin_modelo(articulo):
        raise LookupError("sin modelo")
    monkeypatch.setattr(registro, "en_produccion", sin_modelo)
    assert cliente.post("/predicciones", json={"articulos": [1]}).status_code == 503
