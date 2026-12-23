# Datathon: predicción de ventas de la Panadería Salvador

Predicción de las unidades que se venderán al día siguiente de los 15 artículos más importantes de una panadería real:
los 5 con más importe de bollería, panadería y pastelería.

## Contenido

| Ruta | Qué hay |
|---|---|
| `notebooks/01_carga.ipynb` | Creación de la base de datos, comparación de métodos de carga y verificación |
| `notebooks/02_eda.ipynb` | Análisis exploratorio, clima y preguntas de negocio |
| `notebooks/03_modelo.ipynb` | Selección de variables, comparación de modelos y predicción de los 15 artículos |
| `notebooks/04_produccion.ipynb` | Registro en MLflow, API REST y predicciones guardadas en MySQL |
| `src/panaderia/` | Código común, pipeline de entrenamiento y API |
| `sql/` | Creación de tablas y consultas analíticas |
| `tests/` | Pruebas automáticas |

## Puesta en marcha

Requisitos: Python 3.11 o superior y MySQL 8.4 con `local_infile` activado.

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt && pip install -e .
cp .env.example .env        # y escribe tu contraseña en DB_PASSWORD
```

**MySQL.** Los resultados se obtuvieron con MySQL 8.4 instalado directamente; en ese caso hay que crear antes la base de datos
con `CREATE DATABASE panaderia;`. Como alternativa se incluye un `docker-compose.yml` (`docker compose up -d`), que no se ha
probado.

Copia en `data/` los ficheros `ArticulosPanaderia.xlsx`, `CantidadPedida.xlsx` y `Calendario.xlsx`, abre `jupyter lab` y ejecuta
los notebooks en orden. Los datos y las credenciales no se suben al repositorio.

Los notebooks 2 y 3 también funcionan sin MySQL: en ese caso leen directamente los Excel.

## Producción

```
MySQL ──> entrenar ──> MLflow (alias "produccion") ──> API REST ──> predecir ──> MySQL (tabla predicciones)
```

Desde la raíz del proyecto, con los datos ya cargados:

```bash
python -m panaderia.entrenar          # elige, evalúa y registra un modelo por artículo
uvicorn panaderia.api:app             # sirve los modelos; documentación en http://127.0.0.1:8000/docs
python -m panaderia.predecir          # en otra terminal: pide las predicciones y las guarda en MySQL
mlflow ui --backend-store-uri sqlite:///mlflow.db --port 5000
pytest                                # pruebas, sin MySQL ni datos reales
```

| Método | Ruta | Qué hace |
|---|---|---|
| GET | `/salud` | Comprueba que la API responde |
| GET | `/articulos` | Lista los artículos con datos |
| POST | `/predicciones` | Predice el día siguiente. Cuerpo: `{"articulos": [3960, 900]}` |

## Decisiones principales

- **Retardos calculados antes de separar entrenamiento y prueba**, para que ningún día se quede sin historial.
- **Validación temporal** con cinco ventanas de 30 días. Nunca se entrena con datos posteriores a los que se predicen.
- **Días sin registro igual a cero ventas**, porque la tienda abre a diario.
- **Festivos oficiales añadidos** al calendario original, que no incluía el 28 de febrero, el 1 de mayo ni el 8 de diciembre.
- **Referencias simples** (semana anterior y media de cuatro semanas) para comprobar si el modelo aporta algo.
- **Clima analizado, pero fuera del modelo final:** en validación, el error baja en 10 de los 15 artículos al quitarlo.

## Resultados

- **Carga:** `LOAD DATA INFILE` es el método más rápido de los cuatro, unas 12 veces más que insertar fila a fila.
- **Artículo 3960:** MAE de 33,7 unidades en los últimos 30 días, frente a 40,0 de la media de cuatro semanas.
- **Los 15 artículos:** el modelo mejora a esa media en 12. Los puntos débiles son el 900 y la pastelería.
