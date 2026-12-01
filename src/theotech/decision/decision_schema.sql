-- Core Moral Decision Engine audit store (PostgreSQL 16).
-- One row per decision (latest state) plus an append-only history of every saved version.

CREATE TABLE IF NOT EXISTS moral_decisions (
    id               TEXT PRIMARY KEY,
    agent_id         TEXT NOT NULL,
    status           TEXT NOT NULL CHECK (status IN ('chosen', 'refrain', 'escalate')),
    chosen_option    TEXT,
    awaiting_review  BOOLEAN NOT NULL DEFAULT FALSE,
    parent_id        TEXT REFERENCES moral_decisions (id),
    created_at       TIMESTAMPTZ NOT NULL,
    updated_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
    document         JSONB NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_moral_decisions_agent ON moral_decisions (agent_id, created_at);
CREATE INDEX IF NOT EXISTS idx_moral_decisions_review ON moral_decisions (agent_id) WHERE awaiting_review;

CREATE TABLE IF NOT EXISTS moral_decision_history (
    id           BIGSERIAL PRIMARY KEY,
    decision_id  TEXT NOT NULL REFERENCES moral_decisions (id),
    saved_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    document     JSONB NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_moral_decision_history ON moral_decision_history (decision_id, id);

-- History is append-only.
CREATE OR REPLACE FUNCTION moral_decision_history_immutable() RETURNS trigger AS $$
BEGIN
    RAISE EXCEPTION 'moral_decision_history is append-only';
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_moral_decision_history_immutable ON moral_decision_history;
CREATE TRIGGER trg_moral_decision_history_immutable
    BEFORE UPDATE OR DELETE ON moral_decision_history
    FOR EACH ROW EXECUTE FUNCTION moral_decision_history_immutable();
