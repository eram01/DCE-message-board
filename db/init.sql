-- Runs once, on the first start of an empty db-data volume
-- (mounted into /docker-entrypoint-initdb.d/ by docker-compose.yml).

CREATE TABLE IF NOT EXISTS messages (
    id         SERIAL PRIMARY KEY,
    author     VARCHAR(50)  NOT NULL,
    body       VARCHAR(500) NOT NULL,
    created_at TIMESTAMPTZ  NOT NULL DEFAULT now()
);

-- Seed row so the page shows something before anyone posts.
INSERT INTO messages (author, body) VALUES ('System', 'Hello from PostgreSQL!');
