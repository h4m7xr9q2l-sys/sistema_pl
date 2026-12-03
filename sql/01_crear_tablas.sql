DROP TABLE IF EXISTS resultado_recurso, resultado_producto, escenario, consumo, recurso, producto, caso CASCADE;

CREATE TABLE caso (
    id_caso         SERIAL PRIMARY KEY,
    nombre          VARCHAR(100) NOT NULL UNIQUE,
    descripcion     TEXT,
    sentido         VARCHAR(3) NOT NULL CHECK (sentido IN ('max', 'min')),
    fecha_creacion  TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE producto (
    id_producto     SERIAL PRIMARY KEY,
    id_caso         INTEGER NOT NULL REFERENCES caso(id_caso) ON DELETE CASCADE,
    nombre          VARCHAR(100) NOT NULL,
    unidad          VARCHAR(30) NOT NULL DEFAULT 'unidad',
    valor_unitario  NUMERIC(12,2) NOT NULL DEFAULT 0,
    minimo          NUMERIC(14,4) NOT NULL DEFAULT 0 CHECK (minimo >= 0),
    maximo          NUMERIC(14,4) CHECK (maximo IS NULL OR maximo >= minimo),
    UNIQUE (id_caso, nombre)
);

CREATE TABLE recurso (
    id_recurso       SERIAL PRIMARY KEY,
    id_caso          INTEGER NOT NULL REFERENCES caso(id_caso) ON DELETE CASCADE,
    nombre           VARCHAR(100) NOT NULL,
    unidad           VARCHAR(30) NOT NULL,
    disponibilidad   NUMERIC(14,4) NOT NULL CHECK (disponibilidad >= 0),
    tipo_restriccion VARCHAR(2) NOT NULL DEFAULT '<=' CHECK (tipo_restriccion IN ('<=', '>=', '=')),
    costo_unitario   NUMERIC(12,4) NOT NULL DEFAULT 0 CHECK (costo_unitario >= 0),
    UNIQUE (id_caso, nombre)
);

CREATE TABLE consumo (
    id_producto  INTEGER NOT NULL REFERENCES producto(id_producto) ON DELETE CASCADE,
    id_recurso   INTEGER NOT NULL REFERENCES recurso(id_recurso) ON DELETE CASCADE,
    cantidad     NUMERIC(12,4) NOT NULL CHECK (cantidad >= 0),
    PRIMARY KEY (id_producto, id_recurso)
);

CREATE TABLE escenario (
    id_escenario    SERIAL PRIMARY KEY,
    id_caso         INTEGER NOT NULL REFERENCES caso(id_caso) ON DELETE CASCADE,
    nombre          VARCHAR(100) NOT NULL,
    fecha           TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    estado          VARCHAR(20) NOT NULL,
    valor_objetivo  NUMERIC(16,4)
);

CREATE TABLE resultado_producto (
    id_escenario    INTEGER NOT NULL REFERENCES escenario(id_escenario) ON DELETE CASCADE,
    id_producto     INTEGER NOT NULL REFERENCES producto(id_producto) ON DELETE CASCADE,
    coef_objetivo   NUMERIC(14,4) NOT NULL,
    cantidad        NUMERIC(14,4) NOT NULL,
    costo_reducido  NUMERIC(14,4),
    PRIMARY KEY (id_escenario, id_producto)
);

CREATE TABLE resultado_recurso (
    id_escenario    INTEGER NOT NULL REFERENCES escenario(id_escenario) ON DELETE CASCADE,
    id_recurso      INTEGER NOT NULL REFERENCES recurso(id_recurso) ON DELETE CASCADE,
    disponibilidad  NUMERIC(14,4) NOT NULL,
    uso             NUMERIC(14,4) NOT NULL,
    holgura         NUMERIC(14,4),
    precio_sombra   NUMERIC(14,4),
    PRIMARY KEY (id_escenario, id_recurso)
);