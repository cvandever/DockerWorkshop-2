-- Project 9 analytics schema bootstrap
-- This script runs automatically when the Postgres container starts for the first time.

CREATE SCHEMA IF NOT EXISTS analytics;

CREATE TABLE IF NOT EXISTS analytics.metrics (
    id            BIGSERIAL PRIMARY KEY,
    collected_at  TIMESTAMPTZ NOT NULL,
    loaded_at     TIMESTAMPTZ NOT NULL,
    payload       JSONB       NOT NULL,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS metrics_collected_at_idx
    ON analytics.metrics (collected_at DESC);

COMMENT ON TABLE analytics.metrics IS 'Metrics ingested by the Project 9 pipeline.';
COMMENT ON COLUMN analytics.metrics.payload IS 'Original transformed record stored as JSON.';
