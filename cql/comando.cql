CREATE TABLE envios_por_id (
    envio_id uuid,
    cliente text,
    fecha date,
    PRIMARY KEY (envio_id)
);

CREATE TABLE seguimiento_ruta (
    envio_id uuid,
    timestamp timestamp,
    ubicacion text,
    estado text,
    PRIMARY KEY (envio_id, timestamp)
);

CREATE TABLE operadores_asignados (
    envio_id uuid,
    nombre_operador text,
    vehiculo text,
    PRIMARY KEY (envio_id)
);