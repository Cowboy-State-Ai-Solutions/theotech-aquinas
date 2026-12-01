-- Virtue Development Tracking
CREATE TABLE virtue_instances (
    id UUID PRIMARY KEY,
    virtue_type VARCHAR(50),
    demonstration_context TEXT,
    strength_level INTEGER,
    timestamp TIMESTAMP,
    supporting_evidence JSONB
);

-- Moral Principle Repository
CREATE TABLE moral_principles (
    id UUID PRIMARY KEY,
    principle_type VARCHAR(50), -- synderesis, natural_law, cultural
    content TEXT,
    certainty_level FLOAT,
    tradition_source VARCHAR(100),
    applications JSONB
);

-- Conscience Formation History
CREATE TABLE conscience_decisions (
    id UUID PRIMARY KEY,
    decision_context TEXT,
    moral_reasoning JSONB,
    anxiety_level FLOAT,
    outcome_evaluation JSONB,
    learning_extracted TEXT
);
