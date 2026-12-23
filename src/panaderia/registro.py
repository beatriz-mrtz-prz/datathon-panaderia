"""Acceso a MLflow: seguimiento de experimentos y registro de modelos."""
import mlflow
from mlflow.exceptions import MlflowException

from .config import EXPERIMENTO, MLFLOW_ARTEFACTOS, MLFLOW_URI

ALIAS = "produccion"


def nombre_modelo(articulo: int) -> str:
    return f"panaderia-{articulo}"


def preparar() -> mlflow.MlflowClient:
    mlflow.set_tracking_uri(MLFLOW_URI)
    return mlflow.MlflowClient()


def preparar_experimento() -> None:
    if mlflow.get_experiment_by_name(EXPERIMENTO) is None:
        mlflow.create_experiment(EXPERIMENTO, artifact_location=MLFLOW_ARTEFACTOS)
    mlflow.set_experiment(EXPERIMENTO)


def en_produccion(articulo: int) -> dict:
    """Modelo con el alias 'produccion' de un artículo. Lanza LookupError si no hay ninguno."""
    try:
        v = preparar().get_model_version_by_alias(nombre_modelo(articulo), ALIAS)
    except MlflowException as error:
        raise LookupError(f"El artículo {articulo} no tiene modelo en producción") from error
    return {"modelo": mlflow.sklearn.load_model(f"models:/{v.name}/{v.version}"),
            "nombre": v.tags["modelo"], "version": int(v.version)}
