-- Predicciones guardadas. tipo = 'prueba' (últimos 30 días, con venta real conocida) o 'produccion' (día siguiente).
CREATE TABLE IF NOT EXISTS predicciones (
    fecha       DATE        NOT NULL,
    articulo    INT         NOT NULL,
    tipo        VARCHAR(12) NOT NULL,
    prediccion  DOUBLE      NOT NULL,
    modelo      VARCHAR(30) NOT NULL,
    version     INT         NOT NULL,
    creada      TIMESTAMP   NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (fecha, articulo, tipo)
);
