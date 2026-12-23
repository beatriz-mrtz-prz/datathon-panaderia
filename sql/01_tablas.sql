-- Tablas con los datos originales. La clave primaria impide cargar dos veces lo mismo.
DROP TABLE IF EXISTS raw_ventas;
CREATE TABLE raw_ventas (
    familia   VARCHAR(20) NOT NULL,
    tipo      VARCHAR(10) NOT NULL,
    fecha     DATE        NOT NULL,
    hora      SMALLINT    NOT NULL,
    articulo  INT         NOT NULL,
    cantidad  DOUBLE      NOT NULL,
    precio    DOUBLE      NOT NULL,
    importe   DOUBLE      NOT NULL,
    PRIMARY KEY (fecha, articulo, tipo, hora)
);

DROP TABLE IF EXISTS raw_pedidos;
CREATE TABLE raw_pedidos (
    familia   VARCHAR(20) NOT NULL,
    tipo      VARCHAR(10) NOT NULL,
    fecha     DATE        NOT NULL,
    articulo  INT         NOT NULL,
    cantidad  DOUBLE      NOT NULL,
    precio    DOUBLE      NOT NULL,
    importe   DOUBLE      NOT NULL
);

DROP TABLE IF EXISTS raw_calendario;
CREATE TABLE raw_calendario (
    fecha    DATE         NOT NULL PRIMARY KEY,
    festivo  VARCHAR(100) NOT NULL
);
