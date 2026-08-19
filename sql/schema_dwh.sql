-- Звёздная схема хранилища данных по закупкам МТР.
-- Таблицы создаются автоматически при первой загрузке через pandas.to_sql,
-- но этот файл — источник правды по структуре для ручного создания/ревью.

CREATE TABLE IF NOT EXISTS dim_supplier (
    supplier_key   VARCHAR(12) PRIMARY KEY,
    supplier_name  VARCHAR(255) NOT NULL
);

CREATE TABLE IF NOT EXISTS dim_material (
    material_key    VARCHAR(12) PRIMARY KEY,
    material_code   VARCHAR(50) NOT NULL,
    material_name   VARCHAR(255) NOT NULL,
    material_group  VARCHAR(255) NOT NULL
);

CREATE TABLE IF NOT EXISTS dim_date (
    date_key  VARCHAR(8) PRIMARY KEY,
    date      DATE NOT NULL,
    year      INT NOT NULL,
    month     INT NOT NULL,
    quarter   INT NOT NULL
);

CREATE TABLE IF NOT EXISTS fact_purchase (
    order_id             VARCHAR(50) PRIMARY KEY,
    contract_id          VARCHAR(50),
    supplier_key         VARCHAR(12) REFERENCES dim_supplier(supplier_key),
    material_key         VARCHAR(12) REFERENCES dim_material(material_key),
    planned_date_key      VARCHAR(8) REFERENCES dim_date(date_key),
    actual_date_key       VARCHAR(8) REFERENCES dim_date(date_key),
    planned_qty           NUMERIC,
    actual_qty             NUMERIC,
    qty_deviation_pct      NUMERIC,
    planned_price          NUMERIC,
    actual_price           NUMERIC,
    price_deviation_pct    NUMERIC,
    delay_days             INT,
    delivery_status        VARCHAR(50),
    price_status           VARCHAR(50),
    batch_date              DATE
);

CREATE INDEX IF NOT EXISTS idx_fact_supplier ON fact_purchase(supplier_key);
CREATE INDEX IF NOT EXISTS idx_fact_material ON fact_purchase(material_key);
CREATE INDEX IF NOT EXISTS idx_fact_batch_date ON fact_purchase(batch_date);
