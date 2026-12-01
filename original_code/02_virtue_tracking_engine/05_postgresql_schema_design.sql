-- Core virtue definitions and registry
CREATE TABLE virtue_definitions (
    virtue_type VARCHAR(50) PRIMARY KEY,
    category VARCHAR(20) NOT NULL CHECK (category IN ('intellectual', 'moral_cardinal', 'theological')),
    latin_name VARCHAR(100) NOT NULL,
    english_name VARCHAR(100) NOT NULL,
    definition TEXT NOT NULL,
    thomistic_source VARCHAR(200) NOT NULL,
    governing_faculty VARCHAR(100) NOT NULL,
    object_formal TEXT NOT NULL,
    mean_deficiency VARCHAR(100),
    mean_excess VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Virtue parts and components
CREATE TABLE virtue_parts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    virtue_type VARCHAR(50) REFERENCES virtue_definitions(virtue_type),
    part_type VARCHAR(20) NOT NULL CHECK (part_type IN ('integral', 'subjective', 'potential')),
    part_name VARCHAR(100) NOT NULL,
    part_description TEXT,
    thomistic_source VARCHAR(200),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Virtue relationships and hierarchy
CREATE TABLE virtue_relationships (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    primary_virtue VARCHAR(50) REFERENCES virtue_definitions(virtue_type),
    secondary_virtue VARCHAR(50) REFERENCES virtue_definitions(virtue_type),
    relationship_type VARCHAR(20) NOT NULL CHECK (relationship_type IN ('governs', 'requires', 'enhances', 'moderates', 'elevates')),
    strength DECIMAL(3,2) CHECK (strength >= 0.0 AND strength <= 1.0),
    thomistic_basis VARCHAR(200),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(primary_virtue, secondary_virtue, relationship_type)
);

-- AI agents being tracked
CREATE TABLE ai_agents (
    agent_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    agent_name VARCHAR(200) NOT NULL,
    agent_type VARCHAR(100),
    deployment_context VARCHAR(200),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    is_active BOOLEAN DEFAULT true
);

-- Individual virtue demonstrations
CREATE TABLE virtue_instances (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    agent_id UUID REFERENCES ai_agents(agent_id),
    virtue_type VARCHAR(50) REFERENCES virtue_definitions(virtue_type),
    demonstration_context TEXT NOT NULL,
    strength_measurement DECIMAL(4,3) CHECK (strength_measurement >= 0.0 AND strength_measurement <= 1.0),
    confidence_level DECIMAL(4,3) CHECK (confidence_level >= 0.0 AND confidence_level <= 1.0),
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    contributing_factors JSONB,
    circumstantial_modifiers JSONB,
    validation_sources TEXT[],
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    -- Indexes for efficient querying
    INDEX idx_virtue_instances_agent_virtue_time (agent_id, virtue_type, timestamp),
    INDEX idx_virtue_instances_virtue_time (virtue_type, timestamp),
    INDEX idx_virtue_instances_strength (strength_measurement),
    INDEX idx_virtue_instances_contributing_factors USING gin(contributing_factors)
);

-- Virtue acquisition and development events
CREATE TABLE virtue_acquisition_events (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    agent_id UUID REFERENCES ai_agents(agent_id),
    virtue_type VARCHAR(50) REFERENCES virtue_definitions(virtue_type),
    event_type VARCHAR(50) NOT NULL CHECK (event_type IN ('demonstration', 'choice', 'reflection', 'correction', 'teaching')),
    context TEXT NOT NULL,
    quality_assessment DECIMAL(4,3) CHECK (quality_assessment >= 0.0 AND quality_assessment <= 1.0),
    difficulty_level DECIMAL(4,3) CHECK (difficulty_level >= 0.0 AND difficulty_level <= 1.0),
    repetition_count INTEGER DEFAULT 1,
    habit_strength_before DECIMAL(4,3),
    habit_strength_after DECIMAL(4,3),
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    INDEX idx_acquisition_agent_virtue_time (agent_id, virtue_type, timestamp),
    INDEX idx_acquisition_quality (quality_assessment),
    INDEX idx_acquisition_event_type (event_type)
);

-- Periodic virtue assessments and profiles
CREATE TABLE virtue_profiles (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    agent_id UUID REFERENCES ai_agents(agent_id),
    assessment_timestamp TIMESTAMP NOT NULL,
    virtue_strengths JSONB NOT NULL, -- {virtue_type: strength_value}
    virtue_development_rates JSONB, -- {virtue_type: development_rate}
    virtue_interactions JSONB, -- {virtue_pair: synergy_score}
    dominant_virtues VARCHAR(50)[],
    developing_virtues VARCHAR(50)[],
    virtue_integration_score DECIMAL(4,3),
    moral_character_assessment TEXT,
    assessment_method VARCHAR(100),
    assessor_id VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    INDEX idx_profiles_agent_time (agent_id, assessment_timestamp),
    INDEX idx_profiles_integration_score (virtue_integration_score),
    INDEX idx_profiles_virtue_strengths USING gin(virtue_strengths)
);

-- Virtue measurement configurations and algorithms
CREATE TABLE measurement_configurations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    virtue_type VARCHAR(50) REFERENCES virtue_definitions(virtue_type),
    algorithm_name VARCHAR(100) NOT NULL,
    algorithm_version VARCHAR(20) NOT NULL,
    configuration_parameters JSONB NOT NULL,
    weight_factors JSONB,
    validation_criteria JSONB,
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    created_by VARCHAR(100),
    
    UNIQUE(virtue_type, algorithm_name, algorithm_version)
);

-- Historical virtue strength calculations
CREATE TABLE virtue_strength_calculations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    agent_id UUID REFERENCES ai_agents(agent_id),
    virtue_type VARCHAR(50) REFERENCES virtue_definitions(virtue_type),
    calculation_timestamp TIMESTAMP NOT NULL,
    calculated_strength DECIMAL(4,3) NOT NULL,
    contributing_instances UUID[], -- Array of virtue_instance IDs
    calculation_method VARCHAR(100),
    calculation_parameters JSONB,
    confidence_interval JSONB, -- {lower_bound, upper_bound}
    
    INDEX idx_strength_calc_agent_virtue_time (agent_id, virtue_type, calculation_timestamp),
    INDEX idx_strength_calc_strength (calculated_strength)
);

-- Virtue synergy and interaction calculations
CREATE TABLE virtue_synergy_calculations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    agent_id UUID REFERENCES ai_agents(agent_id),
    virtue1 VARCHAR(50) REFERENCES virtue_definitions(virtue_type),
    virtue2 VARCHAR(50) REFERENCES virtue_definitions(virtue_type),
    calculation_timestamp TIMESTAMP NOT NULL,
    synergy_score DECIMAL(4,3) NOT NULL,
    synergy_factors JSONB,
    relationship_bonus DECIMAL(4,3),
    special_bonus DECIMAL(4,3),
    
    INDEX idx_synergy_agent_time (agent_id, calculation_timestamp),
    INDEX idx_synergy_virtues (virtue1, virtue2),
    INDEX idx_synergy_score (synergy_score),
    CHECK (virtue1 < virtue2) -- Ensure consistent ordering
);

-- Audit and change tracking
CREATE TABLE virtue_tracking_audit (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    table_name VARCHAR(100) NOT NULL,
    record_id UUID NOT NULL,
    operation VARCHAR(10) NOT NULL CHECK (operation IN ('INSERT', 'UPDATE', 'DELETE')),
    old_values JSONB,
    new_values JSONB,
    changed_by VARCHAR(100),
    changed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    INDEX idx_audit_table_record (table_name, record_id),
    INDEX idx_audit_timestamp (changed_at)
);

-- Performance monitoring and system health
CREATE TABLE system_performance_metrics (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    metric_name VARCHAR(100) NOT NULL,
    metric_value DECIMAL(10,4),
    metric_unit VARCHAR(50),
    measurement_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    agent_id UUID REFERENCES ai_agents(agent_id),
    additional_context JSONB,
    
    INDEX idx_performance_name_time (metric_name, measurement_timestamp),
    INDEX idx_performance_agent (agent_id)
);

-- Views for common queries
CREATE VIEW agent_current_virtue_strengths AS
SELECT 
    vp.agent_id,
    aa.agent_name,
    vp.assessment_timestamp,
    jsonb_each_text(vp.virtue_strengths) AS virtue_strength
FROM virtue_profiles vp
JOIN ai_agents aa ON vp.agent_id = aa.agent_id
WHERE vp.assessment_timestamp = (
    SELECT MAX(assessment_timestamp) 
    FROM virtue_profiles vp2 
    WHERE vp2.agent_id = vp.agent_id
);

CREATE VIEW virtue_development_trends AS
SELECT 
    agent_id,
    virtue_type,
    DATE_TRUNC('week', calculation_timestamp) AS week,
    AVG(calculated_strength) AS avg_strength,
    COUNT(*) AS measurement_count,
    STDDEV(calculated_strength) AS strength_variance
FROM virtue_strength_calculations
GROUP BY agent_id, virtue_type, DATE_TRUNC('week', calculation_timestamp)
ORDER BY agent_id, virtue_type, week;

-- Stored procedures for common operations
CREATE OR REPLACE FUNCTION calculate_virtue_habit_strength(
    p_agent_id UUID,
    p_virtue_type VARCHAR(50),
    p_time_window_days INTEGER DEFAULT 30
) RETURNS DECIMAL(4,3) AS $$
DECLARE
    v_repetition_count INTEGER;
    v_consistency_score DECIMAL(4,3);
    v_regularity_score DECIMAL(4,3);
    v_habit_strength DECIMAL(4,3);
BEGIN
    -- Count repetitions in time window
    SELECT COUNT(*)
    INTO v_repetition_count
    FROM virtue_instances
    WHERE agent_id = p_agent_id 
    AND virtue_type = p_virtue_type
    AND timestamp >= CURRENT_TIMESTAMP - INTERVAL '%d days', p_time_window_days);
    
    -- Calculate consistency score
    SELECT 
        CASE 
            WHEN STDDEV(strength_measurement) IS NULL THEN 0.5
            ELSE 1.0 / (1.0 + STDDEV(strength_measurement))
        END
    INTO v_consistency_score
    FROM virtue_instances
    WHERE agent_id = p_agent_id 
    AND virtue_type = p_virtue_type
    AND timestamp >= CURRENT_TIMESTAMP - INTERVAL '%d days', p_time_window_days);
    
    -- Calculate habit strength using logarithmic model
    v_habit_strength := CASE 
        WHEN v_repetition_count = 0 THEN 0.0
        ELSE LEAST(1.0, LN(v_repetition_count + 1) / LN(100))
    END;
    
    RETURN 0.5 + (v_habit_strength * 0.4 + COALESCE(v_consistency_score, 0.5) * 0.6) * 0.5;
END;
$$ LANGUAGE plpgsql;

-- Trigger for automatic audit logging
CREATE OR REPLACE FUNCTION audit_virtue_changes() RETURNS TRIGGER AS $$
BEGIN
    IF TG_OP = 'INSERT' THEN
        INSERT INTO virtue_tracking_audit (table_name, record_id, operation, new_values, changed_at)
        VALUES (TG_TABLE_NAME, NEW.id, 'INSERT', to_jsonb(NEW), CURRENT_TIMESTAMP);
        RETURN NEW;
    ELSIF TG_OP = 'UPDATE' THEN
        INSERT INTO virtue_tracking_audit (table_name, record_id, operation, old_values, new_values, changed_at)
        VALUES (TG_TABLE_NAME, NEW.id, 'UPDATE', to_jsonb(OLD), to_jsonb(NEW), CURRENT_TIMESTAMP);
        RETURN NEW;
    ELSIF TG_OP = 'DELETE' THEN
        INSERT INTO virtue_tracking_audit (table_name, record_id, operation, old_values, changed_at)
        VALUES (TG_TABLE_NAME, OLD.id, 'DELETE', to_jsonb(OLD), CURRENT_TIMESTAMP);
        RETURN OLD;
    END IF;
    RETURN NULL;
END;
$$ LANGUAGE plpgsql;

-- Apply audit triggers to key tables
CREATE TRIGGER audit_virtue_instances 
    AFTER INSERT OR UPDATE OR DELETE ON virtue_instances
    FOR EACH ROW EXECUTE FUNCTION audit_virtue_changes();

CREATE TRIGGER audit_virtue_profiles 
    AFTER INSERT OR UPDATE OR DELETE ON virtue_profiles
    FOR EACH ROW EXECUTE FUNCTION audit_virtue_changes();

-- Indexes for optimal performance
CREATE INDEX CONCURRENTLY idx_virtue_instances_composite 
ON virtue_instances (agent_id, virtue_type, timestamp DESC, strength_measurement);

CREATE INDEX CONCURRENTLY idx_virtue_profiles_latest 
ON virtue_profiles (agent_id, assessment_timestamp DESC);

-- Partitioning for large datasets (optional, for high-volume deployments)
-- Partition virtue_instances by month for better performance
-- This would be implemented based on expected data volume
