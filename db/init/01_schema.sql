-- Executed automatically by the postgres container on the FIRST start
-- (only when the data volume is empty).

CREATE TABLE IF NOT EXISTS metadata_table (
    id       SERIAL PRIMARY KEY,
    category VARCHAR(20) NOT NULL
             CHECK (category IN ('vegetação', 'solo exposto', 'água')),
    date     DATE NOT NULL,
    origin   VARCHAR(50) NOT NULL,
    path     TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS intent (
    id    SERIAL PRIMARY KEY,
    name  VARCHAR(50) NOT NULL UNIQUE,
    query TEXT NOT NULL,          -- uses the {where} placeholder for filters
    kind  VARCHAR(10) NOT NULL CHECK (kind IN ('count', 'list', 'group'))
);

CREATE TABLE IF NOT EXISTS intent_example (
    id        SERIAL PRIMARY KEY,
    intent_id INT NOT NULL REFERENCES intent (id) ON DELETE CASCADE,
    text      TEXT NOT NULL
);
