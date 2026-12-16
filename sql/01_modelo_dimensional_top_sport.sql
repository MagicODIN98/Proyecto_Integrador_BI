-- TOP SPORT BI | E05 | Paso 1: estructura dimensional
-- Ejecutar una sola vez en una base vacía seleccionada por el usuario.
-- SQL portable entre PostgreSQL y MySQL 8 (motor InnoDB).
-- IDs asignados explícitamente durante la carga, sin SERIAL ni AUTO_INCREMENT.
-- No incluye creación de la base, datos ni comandos propios de un gestor.

CREATE TABLE dim_fecha (
    id_fecha INTEGER PRIMARY KEY,
    fecha DATE UNIQUE,
    anio INTEGER,
    mes INTEGER,
    dia INTEGER,
    trimestre INTEGER
);

CREATE TABLE dim_producto (
    id_producto INTEGER PRIMARY KEY,
    sku VARCHAR(30) NOT NULL UNIQUE,
    seccion VARCHAR(80) NOT NULL,
    tipo VARCHAR(100),
    marca VARCHAR(100),
    descripcion VARCHAR(255),
    color VARCHAR(100),
    talla VARCHAR(40)
);

CREATE TABLE dim_proveedor (
    id_proveedor INTEGER PRIMARY KEY,
    nombre VARCHAR(150) NOT NULL UNIQUE,
    linea_surtida VARCHAR(255),
    ubicacion VARCHAR(150),
    condicion_pago VARCHAR(100)
);

CREATE TABLE dim_pago (
    id_pago INTEGER PRIMARY KEY,
    metodo_pago VARCHAR(80) NOT NULL UNIQUE
);

-- Una fila por SKU y corte de inventario (fotografía de existencias).
-- Si la fecha de corte no está documentada, usar id_fecha = 0.
CREATE TABLE fact_inventario (
    id_fecha INTEGER NOT NULL,
    id_producto INTEGER NOT NULL,
    id_proveedor INTEGER NOT NULL,
    costo_unitario DECIMAL(14,2) NOT NULL,
    precio_unitario DECIMAL(14,2) NOT NULL,
    stock_inicial INTEGER NOT NULL,
    entradas INTEGER NOT NULL,
    salidas INTEGER NOT NULL,
    stock_disponible INTEGER NOT NULL,
    valor_inventario DECIMAL(14,2) NOT NULL,
    stock_minimo INTEGER NOT NULL,
    situacion VARCHAR(40),
    PRIMARY KEY (id_fecha, id_producto),
    FOREIGN KEY (id_fecha) REFERENCES dim_fecha(id_fecha),
    FOREIGN KEY (id_producto) REFERENCES dim_producto(id_producto),
    FOREIGN KEY (id_proveedor) REFERENCES dim_proveedor(id_proveedor)
);

-- Una fila por línea de venta del Excel; un ticket puede contener varios SKU.
CREATE TABLE fact_ventas (
    id_venta INTEGER PRIMARY KEY,
    ticket VARCHAR(40) NOT NULL,
    id_fecha INTEGER NOT NULL,
    id_producto INTEGER NOT NULL,
    id_pago INTEGER NOT NULL,
    piezas INTEGER NOT NULL,
    precio_unitario DECIMAL(14,2) NOT NULL,
    descuento DECIMAL(14,2) NOT NULL,
    importe_cobrado DECIMAL(14,2) NOT NULL,
    costo_unitario DECIMAL(14,2) NOT NULL,
    ganancia_bruta DECIMAL(14,2) NOT NULL,
    atendio VARCHAR(100),
    FOREIGN KEY (id_fecha) REFERENCES dim_fecha(id_fecha),
    FOREIGN KEY (id_producto) REFERENCES dim_producto(id_producto),
    FOREIGN KEY (id_pago) REFERENCES dim_pago(id_pago)
);

-- Una fila por línea de compra del Excel; no presupone fecha de recepción.
CREATE TABLE fact_compras (
    id_compra INTEGER PRIMARY KEY,
    folio VARCHAR(40) NOT NULL,
    id_fecha INTEGER NOT NULL,
    id_producto INTEGER NOT NULL,
    id_proveedor INTEGER NOT NULL,
    id_pago INTEGER NOT NULL,
    piezas INTEGER NOT NULL,
    costo_unitario DECIMAL(14,2) NOT NULL,
    importe_compra DECIMAL(14,2) NOT NULL,
    recibio VARCHAR(100),
    FOREIGN KEY (id_fecha) REFERENCES dim_fecha(id_fecha),
    FOREIGN KEY (id_producto) REFERENCES dim_producto(id_producto),
    FOREIGN KEY (id_proveedor) REFERENCES dim_proveedor(id_proveedor),
    FOREIGN KEY (id_pago) REFERENCES dim_pago(id_pago)
);
