-- TheoTech Virtue Tracking Engine - PostgreSQL schema (tested on PostgreSQL 16)
--
-- Fixes vs. original spec:
--   * Inline "INDEX ..." clauses inside CREATE TABLE (MySQL syntax) moved to CREATE INDEX statements.
--   * calculate_virtue_habit_strength(): malformed INTERVAL '%d days', p) replaced with make_interval().
--   * CREATE INDEX CONCURRENTLY removed (cannot run inside a transaction / migration).
--   * agent_id is TEXT so API-key agent ids need not be UUIDs.
--   * virtue_definitions is seeded with the eleven VirtueType values used by the code.
--   * Audit trigger reads the row's key via to_jsonb() so it also works for tables without "id".

BEGIN;

CREATE TABLE virtue_definitions (
    virtue_type       VARCHAR(50) PRIMARY KEY,
    category          VARCHAR(20) NOT NULL CHECK (category IN ('intellectual', 'moral_cardinal', 'theological')),
    acquisition       VARCHAR(10) NOT NULL DEFAULT 'acquired' CHECK (acquisition IN ('acquired', 'infused')),
    latin_name        VARCHAR(100) NOT NULL,
    english_name      VARCHAR(100) NOT NULL,
    thomistic_source  VARCHAR(200) NOT NULL,
    created_at        TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

INSERT INTO virtue_definitions (virtue_type, category, acquisition, latin_name, english_name, thomistic_source) VALUES
    ('intellectus', 'intellectual',   'acquired', 'Intellectus', 'Understanding', 'ST I-II q.57 a.2'),
    ('scientia',    'intellectual',   'acquired', 'Scientia',    'Science',       'ST I-II q.57 a.2'),
    ('sapientia',   'intellectual',   'acquired', 'Sapientia',   'Wisdom',        'ST I-II q.57 a.2'),
    ('ars',         'intellectual',   'acquired', 'Ars',         'Art',           'ST I-II q.57 aa.3-4'),
    ('prudentia',   'moral_cardinal', 'acquired', 'Prudentia',   'Prudence',      'ST II-II q.47 a.2'),
    ('iustitia',    'moral_cardinal', 'acquired', 'Iustitia',    'Justice',       'ST II-II q.58 a.1'),
    ('fortitudo',   'moral_cardinal', 'acquired', 'Fortitudo',   'Fortitude',     'ST II-II q.123 aa.1-2'),
    ('temperantia', 'moral_cardinal', 'acquired', 'Temperantia', 'Temperance',    'ST II-II q.141 aa.2-4'),
    ('fides',       'theological',    'infused',  'Fides',       'Faith',         'ST II-II q.4 a.1'),
    ('spes',        'theological',    'infused',  'Spes',        'Hope',          'ST II-II q.17 aa.1-2'),
    ('caritas',     'theological',    'infused',  'Caritas',     'Charity',       'ST II-II q.23 a.1');

CREATE TABLE virtue_parts (
    id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    virtue_type      VARCHAR(50) NOT NULL REFERENCES virtue_definitions(virtue_type),
    part_type        VARCHAR(20) NOT NULL CHECK (part_type IN ('integral', 'subjective', 'potential', 'act_or_effect')),
    part_name        VARCHAR(100) NOT NULL,
    thomistic_source VARCHAR(200)
);

CREATE TABLE virtue_relationships (
    id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    primary_virtue    VARCHAR(50) NOT NULL REFERENCES virtue_definitions(virtue_type),
    secondary_virtue  VARCHAR(50) NOT NULL REFERENCES virtue_definitions(virtue_type),
    relationship_type VARCHAR(20) NOT NULL CHECK (relationship_type IN ('governs', 'requires', 'enhances', 'moderates', 'elevates')),
    strength          NUMERIC(3,2) CHECK (strength BETWEEN 0 AND 1),
    thomistic_basis   VARCHAR(300),
    UNIQUE (primary_virtue, secondary_virtue, relationship_type)
);

CREATE TABLE ai_agents (
    agent_id           TEXT PRIMARY KEY,
    agent_name         VARCHAR(200) NOT NULL,
    agent_type         VARCHAR(100),
    deployment_context VARCHAR(200),
    created_at         TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    is_active          BOOLEAN DEFAULT true
);

CREATE TABLE virtue_instances (
    id                       UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    agent_id                 TEXT NOT NULL REFERENCES ai_agents(agent_id),
    virtue_type              VARCHAR(50) NOT NULL REFERENCES virtue_definitions(virtue_type),
    demonstration_context    TEXT NOT NULL,
    strength_measurement     NUMERIC(4,3) NOT NULL CHECK (strength_measurement BETWEEN 0 AND 1),
    confidence_level         NUMERIC(4,3) NOT NULL CHECK (confidence_level BETWEEN 0 AND 1),
    timestamp                TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    contributing_factors     JSONB NOT NULL DEFAULT '{}',
    circumstantial_modifiers JSONB NOT NULL DEFAULT '{}',
    validation_sources       TEXT[] NOT NULL DEFAULT '{}',
    created_at               TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX idx_virtue_instances_agent_virtue_time ON virtue_instances (agent_id, virtue_type, timestamp DESC);
CREATE INDEX idx_virtue_instances_virtue_time ON virtue_instances (virtue_type, timestamp);
CREATE INDEX idx_virtue_instances_factors ON virtue_instances USING gin (contributing_factors);

CREATE TABLE virtue_acquisition_events (
    id                    UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    agent_id              TEXT NOT NULL REFERENCES ai_agents(agent_id),
    virtue_type           VARCHAR(50) NOT NULL REFERENCES virtue_definitions(virtue_type),
    event_type            VARCHAR(50) NOT NULL CHECK (event_type IN ('demonstration', 'choice', 'reflection', 'correction', 'teaching')),
    context               TEXT NOT NULL,
    quality_assessment    NUMERIC(4,3) CHECK (quality_assessment BETWEEN 0 AND 1),
    difficulty_level      NUMERIC(4,3) CHECK (difficulty_level BETWEEN 0 AND 1),
    repetition_count      INTEGER DEFAULT 1,
    habit_strength_before NUMERIC(4,3),
    habit_strength_after  NUMERIC(4,3),
    timestamp             TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX idx_acquisition_agent_virtue_time ON virtue_acquisition_events (agent_id, virtue_type, timestamp);

CREATE TABLE virtue_profiles (
    id                         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    agent_id                   TEXT NOT NULL REFERENCES ai_agents(agent_id),
    assessment_timestamp       TIMESTAMP NOT NULL,
    virtue_strengths           JSONB NOT NULL,
    virtue_development_rates   JSONB,
    virtue_interactions        JSONB,
    dominant_virtues           VARCHAR(50)[],
    developing_virtues         VARCHAR(50)[],
    virtue_integration_score   NUMERIC(4,3),
    moral_character_assessment TEXT,
    assessment_method          VARCHAR(100),
    created_at                 TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX idx_profiles_agent_time ON virtue_profiles (agent_id, assessment_timestamp DESC);
CREATE INDEX idx_profiles_strengths ON virtue_profiles USING gin (virtue_strengths);

CREATE TABLE virtue_strength_calculations (
    id                     UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    agent_id               TEXT NOT NULL REFERENCES ai_agents(agent_id),
    virtue_type            VARCHAR(50) NOT NULL REFERENCES virtue_definitions(virtue_type),
    calculation_timestamp  TIMESTAMP NOT NULL,
    calculated_strength    NUMERIC(4,3) NOT NULL,
    contributing_instances UUID[],
    calculation_method     VARCHAR(100),
    calculation_parameters JSONB,
    confidence_interval    JSONB
);
CREATE INDEX idx_strength_calc_agent_virtue_time ON virtue_strength_calculations (agent_id, virtue_type, calculation_timestamp);

CREATE TABLE virtue_tracking_audit (
    id         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    table_name VARCHAR(100) NOT NULL,
    record_id  TEXT,
    operation  VARCHAR(10) NOT NULL CHECK (operation IN ('INSERT', 'UPDATE', 'DELETE')),
    old_values JSONB,
    new_values JSONB,
    changed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX idx_audit_table_record ON virtue_tracking_audit (table_name, record_id);

-- Latest strength per agent and virtue
CREATE VIEW agent_current_virtue_strengths AS
SELECT DISTINCT ON (vp.agent_id)
       vp.agent_id, aa.agent_name, vp.assessment_timestamp, vp.virtue_strengths
FROM virtue_profiles vp
JOIN ai_agents aa ON aa.agent_id = vp.agent_id
ORDER BY vp.agent_id, vp.assessment_timestamp DESC;

CREATE VIEW virtue_development_trends AS
SELECT agent_id, virtue_type,
       date_trunc('week', calculation_timestamp) AS week,
       AVG(calculated_strength)    AS avg_strength,
       COUNT(*)                    AS measurement_count,
       STDDEV(calculated_strength) AS strength_stddev
FROM virtue_strength_calculations
GROUP BY agent_id, virtue_type, date_trunc('week', calculation_timestamp);

-- Mirrors HabitStrengthModel.calculate_habit_strength (same weights) for in-database use.
CREATE OR REPLACE FUNCTION calculate_virtue_habit_strength(
    p_agent_id TEXT,
    p_virtue_type VARCHAR(50),
    p_time_window_days INTEGER DEFAULT 30
) RETURNS NUMERIC AS $$
DECLARE
    v_count       INTEGER;
    v_consistency NUMERIC;
    v_repetition  NUMERIC;
BEGIN
    SELECT COUNT(*),
           CASE WHEN COUNT(*) < 2 THEN 0.5
                ELSE 1.0 / (1.0 + VAR_POP(strength_measurement)) END
      INTO v_count, v_consistency
      FROM virtue_instances
     WHERE agent_id = p_agent_id
       AND virtue_type = p_virtue_type
       AND timestamp >= CURRENT_TIMESTAMP - make_interval(days => p_time_window_days);

    v_repetition := CASE WHEN v_count = 0 THEN 0
                         ELSE LEAST(1.0, LN(v_count + 1) / LN(100)) END;

    -- regularity and recency are not computed in SQL; assume neutral 0.5 each
    RETURN 0.5 + v_repetition * 0.4 + 0.5 * 0.2 + 0.5 * 0.2 + v_consistency * 0.2;
END;
$$ LANGUAGE plpgsql STABLE;

CREATE OR REPLACE FUNCTION audit_virtue_changes() RETURNS TRIGGER AS $$
BEGIN
    IF TG_OP = 'DELETE' THEN
        INSERT INTO virtue_tracking_audit (table_name, record_id, operation, old_values)
        VALUES (TG_TABLE_NAME, to_jsonb(OLD)->>'id', TG_OP, to_jsonb(OLD));
        RETURN OLD;
    END IF;
    INSERT INTO virtue_tracking_audit (table_name, record_id, operation, old_values, new_values)
    VALUES (TG_TABLE_NAME, to_jsonb(NEW)->>'id', TG_OP,
            CASE WHEN TG_OP = 'UPDATE' THEN to_jsonb(OLD) END, to_jsonb(NEW));
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER audit_virtue_instances AFTER INSERT OR UPDATE OR DELETE ON virtue_instances
    FOR EACH ROW EXECUTE FUNCTION audit_virtue_changes();
CREATE TRIGGER audit_virtue_profiles AFTER INSERT OR UPDATE OR DELETE ON virtue_profiles
    FOR EACH ROW EXECUTE FUNCTION audit_virtue_changes();

COMMIT;
