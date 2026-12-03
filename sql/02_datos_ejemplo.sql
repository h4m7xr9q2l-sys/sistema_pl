SET client_encoding = 'UTF8';

INSERT INTO caso (nombre, descripcion, sentido)
VALUES ('Taller textil', 'Caso de prueba: producción de chamarras y buzos', 'max');

INSERT INTO producto (id_caso, nombre, unidad, valor_unitario, minimo, maximo) VALUES
(1, 'Chamarra', 'prenda', 180, 20, NULL),
(1, 'Buzo',     'prenda', 110,  0, 120);

INSERT INTO recurso (id_caso, nombre, unidad, disponibilidad, tipo_restriccion, costo_unitario) VALUES
(1, 'Tela',             'metro',  300, '<=', 20),
(1, 'Horas de costura', 'hora',   270, '<=',  0),
(1, 'Cierres',          'unidad',  60, '<=',  5);

INSERT INTO consumo (id_producto, id_recurso, cantidad) VALUES
(1, 1, 2.5),
(1, 2, 3),
(1, 3, 1),
(2, 1, 2),
(2, 2, 1.5);