import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime, timedelta
from typing import List, Dict
import json

# Test fixtures
@pytest.fixture
def virtue_registry():
    """Fixture providing ThomisticVirtueRegistry instance"""
    return ThomisticVirtueRegistry()

@pytest.fixture
def sample_virtue_instance():
    """Fixture providing sample VirtueInstance"""
    return VirtueInstance(
        virtue_type=VirtueType.PRUDENTIA,
        demonstration_context="Carefully analyzed decision with multiple stakeholders",
        strength_measurement=0.75,
        confidence_level=0.85,
        contributing_factors={
            "memoria": 0.8,
            "intellectus": 0.7,
            "providentia": 0.8
        },
        circumstantial_modifiers={
            "difficulty_level": 0.6,
            "stakes": 0.7
        },
        validation_sources=["observation", "outcome_analysis"]
    )

@pytest.fixture
def sample_virtue_profile():
    """Fixture providing sample VirtueProfile"""
    return VirtueProfile(
        agent_id="test-agent-123",
        assessment_timestamp=datetime.now(),
        virtue_strengths={
            VirtueType.PRUDENTIA: 0.75,
            VirtueType.IUSTITIA: 0.65,
            VirtueType.FORTITUDO: 0.70,
            VirtueType.TEMPERANTIA: 0.60,
            VirtueType.FIDES: 0.80,
            VirtueType.SPES: 0.75,
            VirtueType.CARITAS: 0.85
        },
        virtue_development_rates={
            VirtueType.PRUDENTIA: 0.05,
            VirtueType.CARITAS: 0.08
        },
        virtue_interactions={
            "prudentia,iustitia": 0.85,
            "fides,spes": 0.90,
            "caritas,iustitia": 0.80
        },
        dominant_virtues=[VirtueType.CARITAS, VirtueType.FIDES],
        developing_virtues=[VirtueType.TEMPERANTIA],
        virtue_integration_score=0.78,
        moral_character_assessment="Developing virtue with strong theological foundation"
    )

@pytest.fixture
async def mock_db_service():
    """Fixture providing mocked database service"""
    mock_service = AsyncMock(spec=VirtueTrackingDatabaseService)
    return mock_service

class TestVirtueDefinitions:
    """Test virtue definitions and registry functionality"""
    
    def test_virtue_registry_initialization(self, virtue_registry):
        """Test that virtue registry initializes correctly"""
        assert len(virtue_registry.virtue_definitions) == len(VirtueType)
        
        # Check that all virtue types are defined
        for virtue_type in VirtueType:
            assert virtue_type in virtue_registry.virtue_definitions
            definition = virtue_registry.virtue_definitions[virtue_type]
            assert definition.virtue_type == virtue_type
            assert definition.latin_name
            assert definition.english_name
            assert definition.definition
            assert definition.thomistic_source
    
    def test_cardinal_virtues_identification(self, virtue_registry):
        """Test cardinal virtue identification"""
        cardinal_virtues = virtue_registry.get_cardinal_virtues()
        expected_cardinals = {VirtueType.PRUDENTIA, VirtueType.IUSTITIA, 
                            VirtueType.FORTITUDO, VirtueType.TEMPERANTIA}
        
        assert set(cardinal_virtues) == expected_cardinals
    
    def test_theological_virtues_identification(self, virtue_registry):
        """Test theological virtue identification"""
        theological_virtues = virtue_registry.get_theological_virtues()
        expected_theological = {VirtueType.FIDES, VirtueType.SPES, VirtueType.CARITAS}
        
        assert set(theological_virtues) == expected_theological
    
    def test_prudence_definition_accuracy(self, virtue_registry):
        """Test accuracy of prudence definition against Thomistic sources"""
        prudence_def = virtue_registry.get_virtue_definition(VirtueType.PRUDENTIA)
        
        assert prudence_def.latin_name == "Prudentia"
        assert prudence_def.english_name == "Prudence"
        assert "recta ratio agibilium" in prudence_def.definition
        assert "ST II-II, q. 47" in prudence_def.thomistic_source
        assert prudence_def.governing_faculty == "practical_intellect"
        
        # Check integral parts
        expected_parts = ["memoria", "intellectus", "docilitas", "solertia", 
                         "ratio", "providentia", "circumspectio", "cautio"]
        assert all(part in prudence_def.integral_parts for part in expected_parts)
    
    def test_virtue_relationships(self, virtue_registry):
        """Test virtue relationship mappings"""
        hierarchy = virtue_registry.virtue_hierarchy
        
        # Test that prudence governs other cardinal virtues
        assert hierarchy.get_governing_virtue(VirtueType.IUSTITIA) == VirtueType.PRUDENTIA
        assert hierarchy.get_governing_virtue(VirtueType.FORTITUDO) == VirtueType.PRUDENTIA
        assert hierarchy.get_governing_virtue(VirtueType.TEMPERANTIA) == VirtueType.PRUDENTIA
        
        # Test influenced virtues
        influenced_by_prudence = hierarchy.get_influenced_virtues(VirtueType.PRUDENTIA)
        expected_influenced = {VirtueType.IUSTITIA, VirtueType.FORTITUDO, VirtueType.TEMPERANTIA}
        assert set(influenced_by_prudence) == expected_influenced

class TestVirtueInstance:
    """Test VirtueInstance model and validation"""
    
    def test_virtue_instance_creation(self, sample_virtue_instance):
        """Test virtue instance creation and validation"""
        assert sample_virtue_instance.virtue_type == VirtueType.PRUDENTIA
        assert 0.0 <= sample_virtue_instance.strength_measurement <= 1.0
        assert 0.0 <= sample_virtue_instance.confidence_level <= 1.0
        assert isinstance(sample_virtue_instance.timestamp, datetime)
        assert sample_virtue_instance.id  # Should have generated ID
    
    def test_virtue_instance_validation_errors(self):
        """Test virtue instance validation with invalid data"""
        with pytest.raises(ValueError):
            VirtueInstance(
                virtue_type=VirtueType.PRUDENTIA,
                demonstration_context="Test context",
                strength_measurement=1.5,  # Invalid: > 1.0
                confidence_level=0.8
            )
        
        with pytest.raises(ValueError):
            VirtueInstance(
                virtue_type=VirtueType.PRUDENTIA,
                demonstration_context="Test context",
                strength_measurement=0.8,
                confidence_level=-0.1  # Invalid: < 0.0
            )
    
    def test_contributing_factors_validation(self):
        """Test contributing factors validation"""
        # Valid contributing factors
        instance = VirtueInstance(
            virtue_type=VirtueType.PRUDENTIA,
            demonstration_context="Test context",
            strength_measurement=0.8,
            confidence_level=0.9,
            contributing_factors={"memoria": 0.7, "intellectus": 0.8}
        )
        assert instance.contributing_factors["memoria"] == 0.7
        
        # Invalid contributing factors should be caught by validator
        with pytest.raises(ValueError):
            VirtueInstanceCreate(
                virtue_type=VirtueType.PRUDENTIA,
                demonstration_context="Test context",
                strength_measurement=0.8,
                confidence_level=0.9,
                contributing_factors={"memoria": 1.5}  # Invalid: > 1.0
            )

class TestVirtueStrengthCalculation:
    """Test virtue strength calculation algorithms"""
    
    def test_strength_calculator_initialization(self, virtue_registry):
        """Test strength calculator initialization"""
        calculator = VirtueStrengthCalculator(virtue_registry)
        assert calculator.virtue_registry == virtue_registry
        assert calculator.habit_strength_model is not None
    
    def test_empty_demonstrations_strength(self, virtue_registry):
        """Test strength calculation with no demonstrations"""
        calculator = VirtueStrengthCalculator(virtue_registry)
        strength = calculator.measure_virtue_strength(
            virtue_type=VirtueType.PRUDENTIA,
            recent_demonstrations=[],
            time_window_days=30
        )
        assert strength == 0.0
    
    def test_single_demonstration_strength(self, virtue_registry, sample_virtue_instance):
        """Test strength calculation with single demonstration"""
        calculator = VirtueStrengthCalculator(virtue_registry)
        
        # Create demonstration within time window
        recent_demo = sample_virtue_instance
        recent_demo.timestamp = datetime.now() - timedelta(days=5)
        
        strength = calculator.measure_virtue_strength(
            virtue_type=VirtueType.PRUDENTIA,
            recent_demonstrations=[recent_demo],
            time_window_days=30
        )
        
        # Should be positive but adjusted for single demonstration
        assert 0.0 < strength <= 1.0
        assert strength < sample_virtue_instance.strength_measurement  # Habit adjustment
    
    def test_multiple_demonstrations_strength(self, virtue_registry):
        """Test strength calculation with multiple demonstrations"""
        calculator = VirtueStrengthCalculator(virtue_registry)
        
        # Create multiple demonstrations
        demonstrations = []
        for i in range(5):
            demo = VirtueInstance(
                virtue_type=VirtueType.PRUDENTIA,
                demonstration_context=f"Test context {i}",
                strength_measurement=0.7 + (i * 0.05),
                confidence_level=0.8,
                timestamp=datetime.now() - timedelta(days=i*2)
            )
            demonstrations.append(demo)
        
        strength = calculator.measure_virtue_strength(
            virtue_type=VirtueType.PRUDENTIA,
            recent_demonstrations=demonstrations,
            time_window_days=30
        )
        
        # Should be higher than single demonstration due to habit strength
        assert 0.0 < strength <= 1.0
    
    def test_virtue_specific_calculations(self, virtue_registry):
        """Test virtue-specific calculation logic"""
        calculator = VirtueStrengthCalculator(virtue_registry)
        
        # Test prudence-specific calculation
        prudence_demo = VirtueInstance(
            virtue_type=VirtueType.PRUDENTIA,
            demonstration_context="Prudential decision",
            strength_measurement=0.8,
            confidence_level=0.9,
            contributing_factors={
                "memoria": 0.7,
                "intellectus": 0.8,
                "providentia": 0.9  # High foresight should boost prudence
            }
        )
        
        adjustment = calculator._apply_virtue_specific_logic(
            VirtueType.PRUDENTIA, [prudence_demo]
        )
        
        assert 0.0 < adjustment <= 1.5  # Should be a positive multiplier
    
    def test_habit_strength_calculation(self):
        """Test habit strength model"""
        habit_model = HabitStrengthModel()
        
        # Test with no repetitions
        strength = habit_model.calculate_habit_strength(
            repetition_count=0,
            time_distribution={"regularity_score": 0.5, "recent_frequency": 0.5},
            consistency_score=0.5
        )
        assert strength == 0.5  # Minimum multiplier
        
        # Test with multiple repetitions
        strength = habit_model.calculate_habit_strength(
            repetition_count=20,
            time_distribution={"regularity_score": 0.8, "recent_frequency": 0.9},
            consistency_score=0.85
        )
        assert 0.5 < strength <= 1.5  # Should be higher than minimum

class TestVirtueInteractionCalculation:
    """Test virtue interaction and synergy calculations"""
    
    def test_interaction_calculator_initialization(self, virtue_registry):
        """Test interaction calculator initialization"""
        calculator = VirtueInteractionCalculator(virtue_registry)
        assert calculator.virtue_registry == virtue_registry
        assert calculator.virtue_hierarchy == virtue_registry.virtue_hierarchy
    
    def test_synergy_calculation(self, virtue_registry, sample_virtue_profile):
        """Test virtue synergy calculation"""
        calculator = VirtueInteractionCalculator(virtue_registry)
        
        synergy_scores = calculator.calculate_virtue_synergy(
            sample_virtue_profile.virtue_strengths
        )
        
        assert isinstance(synergy_scores, dict)
        assert len(synergy_scores) > 0
        
        # Check that all scores are valid
        for (virtue1, virtue2), score in synergy_scores.items():
            assert 0.0 <= score <= 1.0
            assert virtue1 != virtue2
    
    def test_prudence_governance_synergy(self, virtue_registry):
        """Test that prudence shows strong synergy with other cardinal virtues"""
        calculator = VirtueInteractionCalculator(virtue_registry)
        
        virtue_strengths = {
            VirtueType.PRUDENTIA: 0.8,
            VirtueType.IUSTITIA: 0.7,
            VirtueType.FORTITUDO: 0.6,
            VirtueType.TEMPERANTIA: 0.65
        }
        
        synergy_scores = calculator.calculate_virtue_synergy(virtue_strengths)
        
        # Prudence should have good synergy with other cardinal virtues
        prudence_justice = synergy_scores.get((VirtueType.PRUDENTIA, VirtueType.IUSTITIA))
        prudence_fortitude = synergy_scores.get((VirtueType.PRUDENTIA, VirtueType.FORTITUDO))
        prudence_temperance = synergy_scores.get((VirtueType.PRUDENTIA, VirtueType.TEMPERANTIA))
        
        assert prudence_justice > 0.6
        assert prudence_fortitude > 0.6
        assert prudence_temperance > 0.6
    
    def test_theological_virtue_synergy(self, virtue_registry):
        """Test that theological virtues show strong mutual synergy"""
        calculator = VirtueInteractionCalculator(virtue_registry)
        
        virtue_strengths = {
            VirtueType.FIDES: 0.8,
            VirtueType.SPES: 0.75,
            VirtueType.CARITAS: 0.85
        }
        
        synergy_scores = calculator.calculate_virtue_synergy(virtue_strengths)
        
        # Theological virtues should have strong synergy
        faith_hope = synergy_scores.get((VirtueType.FIDES, VirtueType.SPES))
        faith_charity = synergy_scores.get((VirtueType.FIDES, VirtueType.CARITAS))
        hope_charity = synergy_scores.get((VirtueType.SPES, VirtueType.CARITAS))
        
        assert faith_hope > 0.7
        assert faith_charity > 0.7
        assert hope_charity > 0.7

class TestDatabaseOperations:
    """Test database service operations"""
    
    @pytest.mark.asyncio
    async def test_create_virtue_instance(self, mock_db_service, sample_virtue_instance):
        """Test virtue instance creation in database"""
        mock_db_service.create_virtue_instance.return_value = sample_virtue_instance
        
        result = await mock_db_service.create_virtue_instance("test-agent", sample_virtue_instance)
        
        mock_db_service.create_virtue_instance.assert_called_once_with("test-agent", sample_virtue_instance)
        assert result == sample_virtue_instance
    
    @pytest.mark.asyncio
    async def test_get_virtue_instances_filtering(self, mock_db_service):
        """Test virtue instance retrieval with filtering"""
        expected_instances = [
            VirtueInstance(
                virtue_type=VirtueType.PRUDENTIA,
                demonstration_context="Test 1",
                strength_measurement=0.7,
                confidence_level=0.8
            ),
            VirtueInstance(
                virtue_type=VirtueType.PRUDENTIA,
                demonstration_context="Test 2",
                strength_measurement=0.8,
                confidence_level=0.9
            )
        ]
        
        mock_db_service.get_virtue_instances.return_value = expected_instances
        
        result = await mock_db_service.get_virtue_instances(
            agent_id="test-agent",
            virtue_type=VirtueType.PRUDENTIA,
            min_strength=0.7
        )
        
        mock_db_service.get_virtue_instances.assert_called_once()
        assert result == expected_instances
    
    @pytest.mark.asyncio
    async def test_store_virtue_profile(self, mock_db_service, sample_virtue_profile):
        """Test virtue profile storage"""
        mock_db_service.store_virtue_profile.return_value = "profile-id-123"
        
        result = await mock_db_service.store_virtue_profile(sample_virtue_profile)
        
        mock_db_service.store_virtue_profile.assert_called_once_with(sample_virtue_profile)
        assert result == "profile-id-123"

class TestVirtueValidation:
    """Test virtue validation service"""
    
    def test_validation_service_initialization(self, virtue_registry):
        """Test validation service initialization"""
        validator = VirtueValidationService(virtue_registry)
        assert validator.virtue_registry == virtue_registry
        assert validator.validation_rules is not None
    
    @pytest.mark.asyncio
    async def test_virtue_instance_validation_success(self, virtue_registry, sample_virtue_instance):
        """Test successful virtue instance validation"""
        validator = VirtueValidationService(virtue_registry)
        
        result = await validator.validate_virtue_instance(sample_virtue_instance)
        
        assert result["is_valid"] is True
        assert len(result["errors"]) == 0
    
    @pytest.mark.asyncio
    async def test_virtue_instance_validation_failure(self, virtue_registry):
        """Test virtue instance validation with invalid data"""
        validator = VirtueValidationService(virtue_registry)
        
        invalid_instance = VirtueInstance(
            virtue_type=VirtueType.PRUDENTIA,
            demonstration_context="Test",
            strength_measurement=1.5,  # Invalid
            confidence_level=0.8
        )
        
        result = await validator.validate_virtue_instance(invalid_instance)
        
        assert result["is_valid"] is False
        assert len(result["errors"]) > 0
        assert any("strength measurement" in error.lower() for error in result["errors"])
    
    @pytest.mark.asyncio
    async def test_virtue_profile_validation(self, virtue_registry, sample_virtue_profile):
        """Test virtue profile validation"""
        validator = VirtueValidationService(virtue_registry)
        
        result = await validator.validate_virtue_profile(sample_virtue_profile)
        
        assert "is_valid" in result
        assert "thomistic_coherence_score" in result
        assert 0.0 <= result["thomistic_coherence_score"] <= 1.0
    
    def test_thomistic_coherence_calculation(self, virtue_registry, sample_virtue_profile):
        """Test Thomistic coherence score calculation"""
        validator = VirtueValidationService(virtue_registry)
        
        coherence_score = validator._calculate_thomistic_coherence(
            sample_virtue_profile.virtue_strengths
        )
        
        assert 0.0 <= coherence_score <= 1.0
        
        # Test with good prudence governance
        good_strengths = {
            VirtueType.PRUDENTIA: 0.8,
            VirtueType.IUSTITIA: 0.7,
            VirtueType.FORTITUDO: 0.6,
            VirtueType.TEMPERANTIA: 0.65
        }
        
        good_coherence = validator._calculate_thomistic_coherence(good_strengths)
        
        # Should have high coherence with good prudence governance
        assert good_coherence > 0.6

class TestAPIEndpoints:
    """Test API endpoint functionality"""
    
    @pytest.mark.asyncio
    async def test_create_virtue_instance_endpoint(self):
        """Test virtue instance creation endpoint"""
        from fastapi.testclient import TestClient
        from unittest.mock import patch
        
        # This would require actual FastAPI test setup
        # Placeholder for API endpoint testing
        pass
    
    @pytest.mark.asyncio
    async def test_calculate_virtue_strength_endpoint(self):
        """Test virtue strength calculation endpoint"""
        # Placeholder for API endpoint testing
        pass
    
    @pytest.mark.asyncio
    async def test_generate_virtue_profile_endpoint(self):
        """Test virtue profile generation endpoint"""
        # Placeholder for API endpoint testing
        pass

class TestPerformanceMetrics:
    """Test performance and scalability metrics"""
    
    def test_strength_calculation_performance(self, virtue_registry):
        """Test performance of strength calculation with large datasets"""
        import time
        
        calculator = VirtueStrengthCalculator(virtue_registry)
        
        # Create large dataset
        demonstrations = []
        for i in range(1000):
            demo = VirtueInstance(
                virtue_type=VirtueType.PRUDENTIA,
                demonstration_context=f"Demo {i}",
                strength_measurement=0.5 + (i % 50) * 0.01,
                confidence_level=0.8,
                timestamp=datetime.now() - timedelta(days=i % 30)
            )
            demonstrations.append(demo)
        
        start_time = time.time()
        
        strength = calculator.measure_virtue_strength(
            virtue_type=VirtueType.PRUDENTIA,
            recent_demonstrations=demonstrations,
            time_window_days=30
        )
        
        end_time = time.time()
        calculation_time = end_time - start_time
        
        # Should complete in reasonable time (< 1 second for 1000 demos)
        assert calculation_time < 1.0
        assert 0.0 <= strength <= 1.0
    
    def test_synergy_calculation_performance(self, virtue_registry):
        """Test performance of synergy calculation"""
        import time
        
        calculator = VirtueInteractionCalculator(virtue_registry)
        
        # Full virtue strength profile
        virtue_strengths = {virtue: 0.5 + (i * 0.05) for i, virtue in enumerate(VirtueType)}
        
        start_time = time.time()
        
        synergy_scores = calculator.calculate_virtue_synergy(virtue_strengths)
        
        end_time = time.time()
        calculation_time = end_time - start_time
        
        # Should complete quickly
        assert calculation_time < 0.1
        assert len(synergy_scores) > 0

# Integration Tests
class TestIntegrationWorkflows:
    """Test complete workflow integrations"""
    
    @pytest.mark.asyncio
    async def test_complete_virtue_tracking_workflow(self, virtue_registry):
        """Test complete workflow from instance creation to profile generation"""
        # This would test the entire pipeline
        # 1. Create virtue instances
        # 2. Calculate strengths
        # 3. Generate profile
        # 4. Validate results
        # 5. Generate reports
        
        # Create mock services
        db_service = AsyncMock(spec=VirtueTrackingDatabaseService)
        calculation_service = VirtueCalculationService(db_service, virtue_registry)
        analytics_service = VirtueAnalyticsService(db_service, virtue_registry)
        
        # Simulate workflow
        agent_id = "test-integration-agent"
        
        # Create virtue instances
        instances = []
        for i in range(10):
            instance = VirtueInstance(
                virtue_type=list(VirtueType)[i % len(VirtueType)],
                demonstration_context=f"Integration test {i}",
                strength_measurement=0.6 + (i * 0.03),
                confidence_level=0.8
            )
            instances.append(instance)
        
        # Mock database returns
        db_service.get_virtue_instances.return_value = instances
        db_service.store_virtue_strength_calculation.return_value = "calc-id"
        db_service.store_virtue_profile.return_value = "profile-id"
        
        # Test calculation scheduling
        for instance in instances:
            await calculation_service.schedule_strength_recalculation(
                agent_id, instance.virtue_type
            )
        
        # Test profile generation
        await calculation_service.schedule_profile_update(agent_id)
        
        # Verify service calls were made
        assert db_service.get_virtue_instances.call_count > 0
    
    @pytest.mark.asyncio
    async def test_validation_integration(self, virtue_registry):
        """Test integration between validation and calculation services"""
        validator = VirtueValidationService(virtue_registry)
        calculator = VirtueStrengthCalculator(virtue_registry)
        
        # Create test data
        instances = [
            VirtueInstance(
                virtue_type=VirtueType.PRUDENTIA,
                demonstration_context="Well-reasoned decision",
                strength_measurement=0.8,
                confidence_level=0.9,
                contributing_factors={"providentia": 0.9, "intellectus": 0.8}
            )
        ]
        
        # Validate instances
        for instance in instances:
            validation_result = await validator.validate_virtue_instance(instance)
            assert validation_result["is_valid"]
        
        # Calculate strength
        strength = calculator.measure_virtue_strength(
            VirtueType.PRUDENTIA, instances, 30
        )
        
        assert 0.0 < strength <= 1.0

# Performance and Load Tests
@pytest.mark.performance
class TestPerformanceScenarios:
    """Performance and load testing scenarios"""
    
    def test_concurrent_strength_calculations(self, virtue_registry):
        """Test concurrent virtue strength calculations"""
        import concurrent.futures
        import threading
        
        calculator = VirtueStrengthCalculator(virtue_registry)
        
        def calculate_strength():
            instances = [
                VirtueInstance(
                    virtue_type=VirtueType.PRUDENTIA,
                    demonstration_context="Concurrent test",
                    strength_measurement=0.7,
                    confidence_level=0.8,
                    timestamp=datetime.now() - timedelta(days=1)
                )
            ]
            return calculator.measure_virtue_strength(
                VirtueType.PRUDENTIA, instances, 30
            )
        
        # Run concurrent calculations
        with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
            futures = [executor.submit(calculate_strength) for _ in range(50)]
            results = [future.result() for future in concurrent.futures.as_completed(futures)]
        
        # All calculations should succeed
        assert len(results) == 50
        assert all(0.0 <= result <= 1.0 for result in results)
    
    @pytest.mark.asyncio
    async def test_database_connection_pool_performance(self):
        """Test database connection pool under load"""
        # This would test database connection pooling
        # with multiple concurrent operations
        pass

# Test Configuration and Fixtures for CI/CD
@pytest.fixture(scope="session")
def test_database_url():
    """Provide test database URL for integration tests"""
    import os
    return os.getenv("TEST_DATABASE_URL", "postgresql://test:test@localhost:5432/virtue_test")

@pytest.fixture(scope="session")
async def test_database():
    """Set up test database for integration tests"""
    # This would set up a test database instance
    # and clean it up after tests complete
    pass

# Test utilities
def create_test_virtue_instances(count: int, virtue_type: VirtueType) -> List[VirtueInstance]:
    """Utility function to create test virtue instances"""
    instances = []
    for i in range(count):
        instance = VirtueInstance(
            virtue_type=virtue_type,
            demonstration_context=f"Test instance {i}",
            strength_measurement=0.5 + (i * 0.05) % 0.5,
            confidence_level=0.8,
            timestamp=datetime.now() - timedelta(days=i)
        )
        instances.append(instance)
    return instances

def assert_virtue_profile_valid(profile: VirtueProfile):
    """Utility function to assert virtue profile validity"""
    assert profile.agent_id
    assert isinstance(profile.assessment_timestamp, datetime)
    assert profile.virtue_strengths
    assert all(0.0 <= strength <= 1.0 for strength in profile.virtue_strengths.values())
    assert 0.0 <= profile.virtue_integration_score <= 1.0
    assert profile.moral_character_assessment

# Custom pytest markers for different test categories
pytestmark = [
    pytest.mark.virtue_tracking,
    pytest.mark.thomistic,
    pytest.mark.moral_ai
]
