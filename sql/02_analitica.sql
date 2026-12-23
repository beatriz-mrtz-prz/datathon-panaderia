-- Los 5 artículos con más importe vendido de cada familia desde mayo de 2021.
DROP TABLE IF EXISTS articulos_top;
CREATE TABLE articulos_top AS
SELECT familia, articulo, importe_total, orden
FROM (
    SELECT familia, articulo, SUM(importe) AS importe_total,
           ROW_NUMBER() OVER (PARTITION BY familia ORDER BY SUM(importe) DESC) AS orden
    FROM raw_ventas
    WHERE tipo = 'VENTA' AND fecha >= '2021-05-01'
    GROUP BY familia, articulo
) AS ranking
WHERE orden <= 5;

-- Una fila por artículo top y día con ventas.
DROP TABLE IF EXISTS ventas_diarias;
CREATE TABLE ventas_diarias AS
SELECT v.familia, v.articulo, v.fecha, c.festivo,
       SUM(v.importe) / SUM(v.cantidad) AS precio,
       SUM(v.cantidad) AS cantidad,
       SUM(v.importe)  AS importe,
       t.orden         AS orden_articulo_familia
FROM raw_ventas AS v
JOIN articulos_top AS t ON t.articulo = v.articulo
LEFT JOIN raw_calendario AS c ON c.fecha = v.fecha
WHERE v.tipo = 'VENTA' AND v.fecha >= '2021-05-01'
GROUP BY v.familia, v.articulo, v.fecha, c.festivo, t.orden;
