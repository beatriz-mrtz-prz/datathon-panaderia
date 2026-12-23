"""Modelos, validación temporal y métricas."""
import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, RegressorMixin
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, r2_score, root_mean_squared_error
from sklearn.model_selection import TimeSeriesSplit
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from .config import INICIO_TEST, SEMILLA
from .variables import columnas

CATEGORICAS = ["dia_semana", "mes"]


def separar(tabla: pd.DataFrame):
    return tabla[tabla.index < INICIO_TEST], tabla[tabla.index >= INICIO_TEST]


def validacion() -> TimeSeriesSplit:
    """Cinco ventanas de 30 días; siempre se entrena con el pasado de cada ventana."""
    return TimeSeriesSplit(n_splits=5, test_size=30)


def _lineal(cols):
    cat = [c for c in CATEGORICAS if c in cols]
    num = [c for c in cols if c not in cat]
    prep = ColumnTransformer([
        ("cat", OneHotEncoder(handle_unknown="ignore"), cat),
        ("num", make_pipeline(SimpleImputer(), StandardScaler()), num),
    ])
    return make_pipeline(prep, Ridge(alpha=10))


def modelos(cols) -> dict:
    return {
        "Ridge": _lineal(cols),
        "RandomForest": make_pipeline(SimpleImputer(), RandomForestRegressor(
            n_estimators=300, min_samples_leaf=3, max_features=0.5, n_jobs=-1, random_state=SEMILLA)),
        "GradientBoosting": HistGradientBoostingRegressor(
            learning_rate=0.05, max_iter=200, max_leaf_nodes=15, min_samples_leaf=20,
            random_state=SEMILLA),
    }


REFERENCIAS = {"Semana anterior": "semana_1", "Media 4 semanas": "media_4_semanas"}


class Referencia(RegressorMixin, BaseEstimator):
    """Devuelve una columna tal cual, para servir una referencia igual que cualquier otro modelo."""

    def __init__(self, columna="media_4_semanas"):
        self.columna = columna

    def fit(self, X, y=None):
        self.n_features_in_ = X.shape[1]
        return self

    def predict(self, X):
        return X[self.columna].to_numpy()


def crear(nombre: str, cols):
    """Modelo sin entrenar a partir del nombre que aparece en las comparativas."""
    return Referencia(REFERENCIAS[nombre]) if nombre in REFERENCIAS else modelos(cols)[nombre]


def metricas(y, pred) -> dict:
    return {
        "MAE": mean_absolute_error(y, pred),
        "RMSE": root_mean_squared_error(y, pred),
        "WAPE": np.abs(np.asarray(y) - np.asarray(pred)).sum() / np.asarray(y).sum(),
        "R2": r2_score(y, pred),
    }


def predecir(modelo, X) -> np.ndarray:
    return np.clip(modelo.predict(X), 0, None)


def evaluar_cv(modelo, train: pd.DataFrame, cols) -> dict:
    """Métricas sobre las predicciones de las cinco ventanas juntas."""
    ys, ps = [], []
    for i, j in validacion().split(train):
        a, b = train.iloc[i], train.iloc[j]
        ys.append(b["cantidad"])
        ps.append(predecir(modelo.fit(a[cols], a["cantidad"]), b[cols]))
    return metricas(np.concatenate(ys), np.concatenate(ps))


def comparar(train: pd.DataFrame, cols=None) -> pd.DataFrame:
    cols = cols or columnas(train)
    ventanas = np.concatenate([j for _, j in validacion().split(train)])
    b = train.iloc[ventanas]
    filas = [{"modelo": n, **metricas(b["cantidad"], b[c])} for n, c in REFERENCIAS.items()]
    filas += [{"modelo": n, **evaluar_cv(m, train, cols)} for n, m in modelos(cols).items()]
    return pd.DataFrame(filas).sort_values("MAE", ignore_index=True)
