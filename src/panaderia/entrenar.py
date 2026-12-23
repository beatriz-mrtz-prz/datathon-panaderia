"""Pipeline de entrenamiento: python -m panaderia.entrenar [--articulos 3960 900]

Para cada artículo: lee las ventas, crea las variables, elige el modelo por validación temporal, lo evalúa en los
últimos 30 días, lo reentrena con todo el histórico, lo registra en MLflow y guarda las predicciones de prueba.
"""
import argparse

import mlflow
import pandas as pd
from mlflow.models import infer_signature

from . import datos, db, modelo, registro, variables


def entrenar_articulo(diarias, articulo, calendario, cliente) -> tuple[dict, pd.DataFrame]:
    tabla = variables.crear_variables(diarias, articulo, calendario)
    train, test = modelo.separar(tabla)
    cols = variables.columnas(tabla)
    familia = diarias.loc[diarias["articulo"] == articulo, "familia"].iloc[0]

    with mlflow.start_run(run_name=str(articulo)) as run:
        cv = modelo.comparar(train, cols).set_index("modelo")
        elegido = cv["MAE"].idxmin()
        pred = modelo.predecir(modelo.crear(elegido, cols).fit(train[cols], train["cantidad"]), test[cols])
        prueba = modelo.metricas(test["cantidad"], pred)
        referencia = modelo.metricas(test["cantidad"], test["media_4_semanas"])

        # El modelo que se sirve aprovecha también los últimos 30 días
        final = modelo.crear(elegido, cols).fit(tabla[cols].astype(float), tabla["cantidad"])

        mlflow.set_tags({"articulo": articulo, "familia": familia})
        mlflow.log_params({"modelo": elegido, "n_variables": len(cols),
                           "datos_desde": tabla.index.min().date(), "datos_hasta": tabla.index.max().date()})
        mlflow.log_metrics({f"validacion_{k}": v for k, v in cv.loc[elegido].items()}
                           | {f"prueba_{k}": v for k, v in prueba.items()}
                           | {f"referencia_{k}": v for k, v in referencia.items()})
        mlflow.log_table(cv.reset_index(), "comparativa.json")
        ejemplo = tabla[cols].astype(float)
        info = mlflow.sklearn.log_model(
            final, name="modelo", signature=infer_signature(ejemplo, final.predict(ejemplo)),
            registered_model_name=registro.nombre_modelo(articulo), serialization_format="cloudpickle")
        version = int(info.registered_model_version)
        cliente.set_model_version_tag(registro.nombre_modelo(articulo), version, "modelo", elegido)
        cliente.set_registered_model_alias(registro.nombre_modelo(articulo), registro.ALIAS, version)

    resumen = {"familia": familia, "articulo": articulo, "modelo": elegido, "version": version,
               "MAE_prueba": prueba["MAE"], "WAPE_prueba": prueba["WAPE"], "WAPE_referencia": referencia["WAPE"]}
    filas = pd.DataFrame({"fecha": test.index, "articulo": articulo, "tipo": "prueba", "prediccion": pred,
                          "modelo": elegido, "version": version})
    return resumen, filas


def entrenar(articulos: list[int] | None = None) -> pd.DataFrame:
    diarias, calendario = datos.cargar_ventas_diarias(), datos.cargar_calendario()
    disponibles = sorted(int(a) for a in diarias["articulo"].unique())
    desconocidos = set(articulos or []) - set(disponibles)
    if desconocidos:
        raise ValueError(f"Artículos sin datos: {sorted(desconocidos)}. Disponibles: {disponibles}")
    cliente = registro.preparar()
    registro.preparar_experimento()
    resumen, predicciones = [], []
    for articulo in articulos or disponibles:
        r, p = entrenar_articulo(diarias, articulo, calendario, cliente)
        resumen.append(r)
        predicciones.append(p)
        print(f"{articulo}: {r['modelo']} v{r['version']}, WAPE en prueba {r['WAPE_prueba']:.1%}")
    n = db.guardar_predicciones(pd.concat(predicciones))
    print(f"{n} predicciones de prueba guardadas en MySQL")
    return pd.DataFrame(resumen)


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    args.add_argument("--articulos", type=int, nargs="*")
    entrenar(args.parse_args().articulos)
