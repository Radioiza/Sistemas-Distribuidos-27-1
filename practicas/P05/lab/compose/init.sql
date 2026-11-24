CREATE TABLE inventario (
    id integer PRIMARY KEY,
    nombre text NOT NULL,
    unidades integer NOT NULL CHECK (unidades >= 0)
);
INSERT INTO inventario VALUES (1, 'Adaptadores de red', 4);
