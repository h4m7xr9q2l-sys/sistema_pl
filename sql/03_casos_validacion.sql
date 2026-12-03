SET client_encoding = 'UTF8';

BEGIN;

DELETE FROM caso WHERE nombre IN ('Desayuno escolar', 'Ensambladora de computadoras', 'Planificación agrícola');

INSERT INTO caso (nombre, descripcion, sentido) VALUES
('Desayuno escolar', 'Ración de mínimo costo que cumple requisitos nutricionales (datos ilustrativos)', 'min'),
('Ensambladora de computadoras', 'Mezcla de equipos de tres gamas según inventario de componentes (datos ilustrativos)', 'max'),
('Planificación agrícola', 'Distribución de hectáreas entre cultivos del altiplano (datos ilustrativos)', 'max');

INSERT INTO producto (id_caso, nombre, unidad, valor_unitario, minimo, maximo)
SELECT c.id_caso, v.nombre, v.unidad, v.valor, v.minimo, v.maximo
FROM (VALUES
    ( 1, 'Desayuno escolar', 'Leche',   'vaso 200 ml', 1.50, 0, 2),
    ( 2, 'Desayuno escolar', 'Pan',     'unidad',      0.50, 0, 2),
    ( 3, 'Desayuno escolar', 'Huevo',   'unidad',      1.00, 0, 1),
    ( 4, 'Desayuno escolar', 'Plátano', 'unidad',      0.70, 1, 1),
    ( 5, 'Ensambladora de computadoras', 'PC Básica', 'equipo', 3500, 0, 50),
    ( 6, 'Ensambladora de computadoras', 'PC Media',  'equipo', 5500, 0, 30),
    ( 7, 'Ensambladora de computadoras', 'PC Alta',   'equipo', 9500, 0, 15),
    ( 8, 'Planificación agrícola', 'Quinua', 'hectárea',  7200, 0, NULL),
    ( 9, 'Planificación agrícola', 'Papa',   'hectárea', 12000, 0, 15),
    (10, 'Planificación agrícola', 'Haba',   'hectárea',  6000, 0, NULL),
    (11, 'Planificación agrícola', 'Cebada', 'hectárea',  2400, 5, NULL)
) AS v(n, caso, nombre, unidad, valor, minimo, maximo)
JOIN caso c ON c.nombre = v.caso
ORDER BY v.n;

INSERT INTO recurso (id_caso, nombre, unidad, disponibilidad, tipo_restriccion, costo_unitario)
SELECT c.id_caso, v.nombre, v.unidad, v.disponibilidad, v.tipo, v.costo
FROM (VALUES
    ( 1, 'Desayuno escolar', 'Calorías',          'kcal', 450, '>=', 0),
    ( 2, 'Desayuno escolar', 'Calorías máximas',  'kcal', 700, '<=', 0),
    ( 3, 'Desayuno escolar', 'Proteína',          'g',     18, '>=', 0),
    ( 4, 'Desayuno escolar', 'Calcio',            'mg',   300, '>=', 0),
    ( 5, 'Ensambladora de computadoras', 'Procesador Ryzen 5',     'unidad',  40, '<=', 1100),
    ( 6, 'Ensambladora de computadoras', 'Procesador Ryzen 7',     'unidad',  25, '<=', 2200),
    ( 7, 'Ensambladora de computadoras', 'Memoria RAM 16 GB',      'módulo', 100, '<=',  350),
    ( 8, 'Ensambladora de computadoras', 'Disco SSD 1 TB',         'unidad',  60, '<=',  450),
    ( 9, 'Ensambladora de computadoras', 'Tarjeta gráfica',        'unidad',  12, '<=', 2800),
    (10, 'Ensambladora de computadoras', 'Placa base y gabinete',  'kit',     80, '<=',  900),
    (11, 'Ensambladora de computadoras', 'Horas de ensamblaje',    'hora',   220, '<=',    0),
    (12, 'Ensambladora de computadoras', 'Horas de pruebas',       'hora',   110, '<=',    0),
    (13, 'Planificación agrícola', 'Tierra cultivable',     'hectárea',     50, '<=', 0),
    (14, 'Planificación agrícola', 'Mano de obra',          'jornal',     1800, '<=', 0),
    (15, 'Planificación agrícola', 'Capital de operación',  'Bs',       200000, '<=', 1)
) AS v(n, caso, nombre, unidad, disponibilidad, tipo, costo)
JOIN caso c ON c.nombre = v.caso
ORDER BY v.n;

INSERT INTO consumo (id_producto, id_recurso, cantidad)
SELECT p.id_producto, r.id_recurso, v.cantidad
FROM (VALUES
    ('Desayuno escolar', 'Leche',   'Calorías', 120),
    ('Desayuno escolar', 'Leche',   'Calorías máximas', 120),
    ('Desayuno escolar', 'Leche',   'Proteína', 6.4),
    ('Desayuno escolar', 'Leche',   'Calcio', 240),
    ('Desayuno escolar', 'Pan',     'Calorías', 160),
    ('Desayuno escolar', 'Pan',     'Calorías máximas', 160),
    ('Desayuno escolar', 'Pan',     'Proteína', 5),
    ('Desayuno escolar', 'Pan',     'Calcio', 20),
    ('Desayuno escolar', 'Huevo',   'Calorías', 75),
    ('Desayuno escolar', 'Huevo',   'Calorías máximas', 75),
    ('Desayuno escolar', 'Huevo',   'Proteína', 6.3),
    ('Desayuno escolar', 'Huevo',   'Calcio', 28),
    ('Desayuno escolar', 'Plátano', 'Calorías', 105),
    ('Desayuno escolar', 'Plátano', 'Calorías máximas', 105),
    ('Desayuno escolar', 'Plátano', 'Proteína', 1.3),
    ('Desayuno escolar', 'Plátano', 'Calcio', 6),
    ('Ensambladora de computadoras', 'PC Básica', 'Procesador Ryzen 5', 1),
    ('Ensambladora de computadoras', 'PC Básica', 'Memoria RAM 16 GB', 1),
    ('Ensambladora de computadoras', 'PC Básica', 'Disco SSD 1 TB', 1),
    ('Ensambladora de computadoras', 'PC Básica', 'Placa base y gabinete', 1),
    ('Ensambladora de computadoras', 'PC Básica', 'Horas de ensamblaje', 2),
    ('Ensambladora de computadoras', 'PC Básica', 'Horas de pruebas', 1),
    ('Ensambladora de computadoras', 'PC Media',  'Procesador Ryzen 7', 1),
    ('Ensambladora de computadoras', 'PC Media',  'Memoria RAM 16 GB', 2),
    ('Ensambladora de computadoras', 'PC Media',  'Disco SSD 1 TB', 1),
    ('Ensambladora de computadoras', 'PC Media',  'Placa base y gabinete', 1),
    ('Ensambladora de computadoras', 'PC Media',  'Horas de ensamblaje', 3),
    ('Ensambladora de computadoras', 'PC Media',  'Horas de pruebas', 1.5),
    ('Ensambladora de computadoras', 'PC Alta',   'Procesador Ryzen 7', 1),
    ('Ensambladora de computadoras', 'PC Alta',   'Memoria RAM 16 GB', 2),
    ('Ensambladora de computadoras', 'PC Alta',   'Disco SSD 1 TB', 2),
    ('Ensambladora de computadoras', 'PC Alta',   'Tarjeta gráfica', 1),
    ('Ensambladora de computadoras', 'PC Alta',   'Placa base y gabinete', 1),
    ('Ensambladora de computadoras', 'PC Alta',   'Horas de ensamblaje', 4),
    ('Ensambladora de computadoras', 'PC Alta',   'Horas de pruebas', 2),
    ('Planificación agrícola', 'Quinua', 'Tierra cultivable', 1),
    ('Planificación agrícola', 'Quinua', 'Mano de obra', 30),
    ('Planificación agrícola', 'Quinua', 'Capital de operación', 3500),
    ('Planificación agrícola', 'Papa',   'Tierra cultivable', 1),
    ('Planificación agrícola', 'Papa',   'Mano de obra', 60),
    ('Planificación agrícola', 'Papa',   'Capital de operación', 7000),
    ('Planificación agrícola', 'Haba',   'Tierra cultivable', 1),
    ('Planificación agrícola', 'Haba',   'Mano de obra', 35),
    ('Planificación agrícola', 'Haba',   'Capital de operación', 2500),
    ('Planificación agrícola', 'Cebada', 'Tierra cultivable', 1),
    ('Planificación agrícola', 'Cebada', 'Mano de obra', 15),
    ('Planificación agrícola', 'Cebada', 'Capital de operación', 1000)
) AS v(caso, producto, recurso, cantidad)
JOIN caso c ON c.nombre = v.caso
JOIN producto p ON p.id_caso = c.id_caso AND p.nombre = v.producto
JOIN recurso r ON r.id_caso = c.id_caso AND r.nombre = v.recurso;

COMMIT;