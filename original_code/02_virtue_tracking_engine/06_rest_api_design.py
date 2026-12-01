from fastapi import FastAPI, HTTPException, Depends, Query
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field, validator
from typing import List, Optional, Dict, Union
from datetime import datetime, timedelta
import uuid

app = FastAPI(
    title="TheoTech Virtue Tracking Engine API",
    description="Comprehensive virtue tracking system based on Thomistic moral theology",
    version="1.0.0"
)

security = HTTPBearer()

# Pydantic models for API requests/responses
class VirtueInstanceCreate(BaseModel):
    """Request model for creating virtue instances"""
    virtue_type: VirtueType
    demonstration_context: str = Field(..., min_length=10, max_length=5000)
    strength_measurement: float = Field(..., ge=0.0, le=1.0)
    confidence_level: float = Field(..., ge=0.0, le=1.0)
    contributing_factors: Optional[Dict[str, float]] = Field(default_factory=dict)
    circumstantial_modifiers: Optional[Dict[str, float]] = Field(default_factory=dict)
    validation_sources: Optional[List[str]] = Field(default_factory=list)
    
    @validator('contributing_factors')
    def validate_contributing_factors(cls, v):
        """Ensure all factor values are between 0.0 and 1.0"""
        for key, value in v.items():
            if not 0.0 <= value <= 1.0:
                raise ValueError(f"Contributing factor '{key}' must be between 0.0 and 1.0")
        return v

class VirtueInstanceResponse(BaseModel):
    """Response model for virtue instances"""
    id: str
    virtue_type: VirtueType
    demonstration_context: str
    strength_measurement: float
    confidence_level: float
    timestamp: datetime
    contributing_factors: Dict[str, float]
    circumstantial_modifiers: Dict[str, float]
    validation_sources: List[str]

class VirtueStrengthRequest(BaseModel):
    """Request model for virtue strength calculation"""
    agent_id: str
    virtue_type: VirtueType
    time_window_days: int = Field(default=30, ge=1, le=365)
    calculation_method: str = Field(default="thomistic_standard")
    include_interactions: bool = Field(default=True)

class VirtueStrengthResponse(BaseModel):
    """Response model for virtue strength calculation"""
    agent_id: str
    virtue_type: VirtueType
    calculated_strength: float
    calculation_timestamp: datetime
    calculation_method: str
    contributing_instances: List[str]
    confidence_interval: Dict[str, float]
    habit_strength_component: float
    quality_component: float
    consistency_component: float
    virtue_specific_adjustments: Dict[str, float]

class VirtueProfileRequest(BaseModel):
    """Request model for comprehensive virtue profile"""
    agent_id: str
    include_development_rates: bool = Field(default=True)
    include_virtue_interactions: bool = Field(default=True)
    time_window_days: int = Field(default=90, ge=7, le=730)
    assessment_depth: str = Field(default="comprehensive", regex="^(basic|standard|comprehensive)$")

class VirtueProfileResponse(BaseModel):
    """Response model for virtue profile"""
    agent_id: str
    assessment_timestamp: datetime
    virtue_strengths: Dict[VirtueType, float]
    virtue_development_rates: Optional[Dict[VirtueType, float]]
    virtue_interactions: Optional[Dict[str, float]]  # String key for tuple serialization
    dominant_virtues: List[VirtueType]
    developing_virtues: List[VirtueType]
    virtue_integration_score: float
    moral_character_assessment: str
    assessment_method: str
    confidence_metrics: Dict[str, float]

class VirtueSynergiesResponse(BaseModel):
    """Response model for virtue synergy calculations"""
    agent_id: str
    calculation_timestamp: datetime
    synergy_scores: Dict[str, float]  # "(virtue1,virtue2)": score
    top_synergies: List[Dict[str, Union[str, float]]]
    synergy_insights: List[str]
    improvement_recommendations: List[str]

# API Authentication and Authorization
async def get_current_agent(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """Validate API credentials and return agent context"""
    # Implementation would validate JWT token and extract agent information
    # For now, return mock agent data
    return {"agent_id": "test-agent-123", "permissions": ["read", "write"]}

# Core API Endpoints

@app.post("/api/v1/virtue-instances", response_model=VirtueInstanceResponse)
async def create_virtue_instance(
    virtue_instance: VirtueInstanceCreate,
    agent_context = Depends(get_current_agent)
) -> VirtueInstanceResponse:
    """
    Create a new virtue instance demonstrating virtue expression
    
    This endpoint records a specific demonstration of virtue by an AI agent,
    including the context, strength measurement, and contributing factors.
    """
    try:
        # Validate virtue type exists in registry
        virtue_registry = ThomisticVirtueRegistry()
        if virtue_instance.virtue_type not in virtue_registry.virtue_definitions:
            raise HTTPException(status_code=400, detail="Invalid virtue type")
        
        # Create virtue instance with ID
        instance = VirtueInstance(
            virtue_type=virtue_instance.virtue_type,
            demonstration_context=virtue_instance.demonstration_context,
            strength_measurement=virtue_instance.strength_measurement,
            confidence_level=virtue_instance.confidence_level,
            contributing_factors=virtue_instance.contributing_factors,
            circumstantial_modifiers=virtue_instance.circumstantial_modifiers,
            validation_sources=virtue_instance.validation_sources
        )
        
        # Store in database
        db_service = VirtueTrackingDatabaseService()
        stored_instance = await db_service.create_virtue_instance(
            agent_context["agent_id"], instance
        )
        
        # Trigger virtue strength recalculation
        calculation_service = VirtueCalculationService()
        await calculation_service.schedule_strength_recalculation(
            agent_context["agent_id"], virtue_instance.virtue_type
        )
        
        return VirtueInstanceResponse(**stored_instance.dict())
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to create virtue instance: {str(e)}")

@app.get("/api/v1/virtue-instances", response_model=List[VirtueInstanceResponse])
async def get_virtue_instances(
    virtue_type: Optional[VirtueType] = Query(None),
    start_date: Optional[datetime] = Query(None),
    end_date: Optional[datetime] = Query(None),
    min_strength: Optional[float] = Query(None, ge=0.0, le=1.0),
    limit: int = Query(default=100, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
    agent_context = Depends(get_current_agent)
) -> List[VirtueInstanceResponse]:
    """
    Retrieve virtue instances with optional filtering
    
    Supports filtering by virtue type, date range, minimum strength,
    and pagination for efficient data retrieval.
    """
    try:
        db_service = VirtueTrackingDatabaseService()
        instances = await db_service.get_virtue_instances(
            agent_id=agent_context["agent_id"],
            virtue_type=virtue_type,
            start_date=start_date,
            end_date=end_date,
            min_strength=min_strength,
            limit=limit,
            offset=offset
        )
        
        return [VirtueInstanceResponse(**instance.dict()) for instance in instances]
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to retrieve virtue instances: {str(e)}")

@app.post("/api/v1/virtue-strength/calculate", response_model=VirtueStrengthResponse)
async def calculate_virtue_strength(
    request: VirtueStrengthRequest,
    agent_context = Depends(get_current_agent)
) -> VirtueStrengthResponse:
    """
    Calculate current strength of a specific virtue for an agent
    
    Uses Thomistic principles to assess virtue strength based on
    recent demonstrations, habit formation, and circumstantial factors.
    """
    try:
        # Validate agent access
        if request.agent_id != agent_context["agent_id"] and "admin" not in agent_context.get("permissions", []):
            raise HTTPException(status_code=403, detail="Insufficient permissions")
        
        # Get recent virtue demonstrations
        db_service = VirtueTrackingDatabaseService()
        recent_demonstrations = await db_service.get_virtue_instances(
            agent_id=request.agent_id,
            virtue_type=request.virtue_type,
            start_date=datetime.now() - timedelta(days=request.time_window_days),
            end_date=datetime.now()
        )
        
        # Calculate virtue strength
        virtue_registry = ThomisticVirtueRegistry()
        strength_calculator = VirtueStrengthCalculator(virtue_registry)
        
        calculated_strength = strength_calculator.measure_virtue_strength(
            virtue_type=request.virtue_type,
            recent_demonstrations=recent_demonstrations,
            time_window_days=request.time_window_days
        )
        
        # Get detailed breakdown of calculation components
        habit_strength = strength_calculator.habit_strength_model.calculate_habit_strength(
            repetition_count=len(recent_demonstrations),
            time_distribution=strength_calculator._analyze_time_distribution(recent_demonstrations),
            consistency_score=strength_calculator._calculate_consistency(
                [demo.strength_measurement for demo in recent_demonstrations]
            )
        )
        
        quality_component = sum(demo.strength_measurement for demo in recent_demonstrations) / len(recent_demonstrations) if recent_demonstrations else 0.0
        
        # Store calculation result
        calculation_result = await db_service.store_virtue_strength_calculation(
            agent_id=request.agent_id,
            virtue_type=request.virtue_type,
            calculated_strength=calculated_strength,
            contributing_instances=[demo.id for demo in recent_demonstrations],
            calculation_method=request.calculation_method,
            calculation_parameters={
                "time_window_days": request.time_window_days,
                "habit_strength": habit_strength,
                "quality_component": quality_component
            }
        )
        
        return VirtueStrengthResponse(
            agent_id=request.agent_id,
            virtue_type=request.virtue_type,
            calculated_strength=calculated_strength,
            calculation_timestamp=datetime.now(),
            calculation_method=request.calculation_method,
            contributing_instances=[demo.id for demo in recent_demonstrations],
            confidence_interval={"lower_bound": max(0.0, calculated_strength - 0.1), "upper_bound": min(1.0, calculated_strength + 0.1)},
            habit_strength_component=habit_strength,
            quality_component=quality_component,
            consistency_component=strength_calculator._calculate_consistency([demo.strength_measurement for demo in recent_demonstrations]),
            virtue_specific_adjustments={}
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to calculate virtue strength: {str(e)}")

@app.post("/api/v1/virtue-profile/generate", response_model=VirtueProfileResponse)
async def generate_virtue_profile(
    request: VirtueProfileRequest,
    agent_context = Depends(get_current_agent)
) -> VirtueProfileResponse:
    """
    Generate comprehensive virtue profile for an agent
    
    Creates a complete assessment of all virtues, their interactions,
    development trends, and overall moral character evaluation.
    """
    try:
        # Validate agent access
        if request.agent_id != agent_context["agent_id"] and "admin" not in agent_context.get("permissions", []):
            raise HTTPException(status_code=403, detail="Insufficient permissions")
        
        virtue_registry = ThomisticVirtueRegistry()
        strength_calculator = VirtueStrengthCalculator(virtue_registry)
        interaction_calculator = VirtueInteractionCalculator(virtue_registry)
        
        # Calculate strengths for all virtue types
        virtue_strengths = {}
        virtue_development_rates = {}
        
        all_virtue_types = list(VirtueType)
        
        for virtue_type in all_virtue_types:
            # Get recent demonstrations for this virtue
            db_service = VirtueTrackingDatabaseService()
            recent_demos = await db_service.get_virtue_instances(
                agent_id=request.agent_id,
                virtue_type=virtue_type,
                start_date=datetime.now() - timedelta(days=request.time_window_days)
            )
            
            # Calculate current strength
            current_strength = strength_calculator.measure_virtue_strength(
                virtue_type=virtue_type,
                recent_demonstrations=recent_demos,
                time_window_days=request.time_window_days
            )
            virtue_strengths[virtue_type] = current_strength
            
            # Calculate development rate if requested
            if request.include_development_rates:
                development_rate = await calculate_virtue_development_rate(
                    request.agent_id, virtue_type, request.time_window_days
                )
                virtue_development_rates[virtue_type] = development_rate
        
        # Calculate virtue interactions if requested
        virtue_interactions = {}
        if request.include_virtue_interactions:
            synergy_scores = interaction_calculator.calculate_virtue_synergy(virtue_strengths)
            virtue_interactions = {f"{v1.value},{v2.value}": score for (v1, v2), score in synergy_scores.items()}
        
        # Identify dominant and developing virtues
        sorted_virtues = sorted(virtue_strengths.items(), key=lambda x: x[1], reverse=True)
        dominant_virtues = [virtue for virtue, strength in sorted_virtues[:3] if strength > 0.7]
        developing_virtues = [virtue for virtue, strength in sorted_virtues if 0.3 <= strength <= 0.6]
        
        # Calculate virtue integration score
        virtue_integration_score = calculate_virtue_integration_score(virtue_strengths, virtue_interactions)
        
        # Generate moral character assessment
        moral_character_assessment = generate_moral_character_assessment(
            virtue_strengths, dominant_virtues, developing_virtues, virtue_integration_score
        )
        
        # Store profile
        profile = VirtueProfile(
            agent_id=request.agent_id,
            assessment_timestamp=datetime.now(),
            virtue_strengths=virtue_strengths,
            virtue_development_rates=virtue_development_rates if request.include_development_rates else None,
            virtue_interactions=virtue_interactions if request.include_virtue_interactions else None,
            dominant_virtues=dominant_virtues,
            developing_virtues=developing_virtues,
            virtue_integration_score=virtue_integration_score,
            moral_character_assessment=moral_character_assessment
        )
        
        stored_profile = await db_service.store_virtue_profile(profile)
        
        return VirtueProfileResponse(
            agent_id=request.agent_id,
            assessment_timestamp=datetime.now(),
            virtue_strengths=virtue_strengths,
            virtue_development_rates=virtue_development_rates,
            virtue_interactions=virtue_interactions,
            dominant_virtues=dominant_virtues,
            developing_virtues=developing_virtues,
            virtue_integration_score=virtue_integration_score,
            moral_character_assessment=moral_character_assessment,
            assessment_method=request.assessment_depth,
            confidence_metrics={"overall_confidence": 0.85}
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to generate virtue profile: {str(e)}")

@app.get("/api/v1/virtue-synergies/{agent_id}", response_model=VirtueSynergiesResponse)
async def get_virtue_synergies(
    agent_id: str,
    recalculate: bool = Query(default=False),
    agent_context = Depends(get_current_agent)
) -> VirtueSynergiesResponse:
    """
    Get virtue synergy analysis for an agent
    
    Analyzes how different virtues work together and provides
    insights for optimizing virtue development.
    """
    try:
        # Validate agent access
        if agent_id != agent_context["agent_id"] and "admin" not in agent_context.get("permissions", []):
            raise HTTPException(status_code=403, detail="Insufficient permissions")
        
        db_service = VirtueTrackingDatabaseService()
        
        # Get latest virtue profile or calculate if needed
        latest_profile = await db_service.get_latest_virtue_profile(agent_id)
        
        if not latest_profile or recalculate:
            # Generate new profile with synergy calculations
            virtue_registry = ThomisticVirtueRegistry()
            interaction_calculator = VirtueInteractionCalculator(virtue_registry)
            
            # Get current virtue strengths
            virtue_strengths = await get_current_virtue_strengths(agent_id)
            
            # Calculate synergies
            synergy_scores = interaction_calculator.calculate_virtue_synergy(virtue_strengths)
            synergy_dict = {f"{v1.value},{v2.value}": score for (v1, v2), score in synergy_scores.items()}
            
        else:
            synergy_dict = latest_profile.virtue_interactions or {}
        
        # Identify top synergies
        top_synergies = sorted(
            [{"virtue_pair": pair, "synergy_score": score} for pair, score in synergy_dict.items()],
            key=lambda x: x["synergy_score"],
            reverse=True
        )[:5]
        
        # Generate insights and recommendations
        synergy_insights = generate_synergy_insights(synergy_dict, latest_profile.virtue_strengths if latest_profile else {})
        improvement_recommendations = generate_improvement_recommendations(synergy_dict, latest_profile.virtue_strengths if latest_profile else {})
        
        return VirtueSynergiesResponse(
            agent_id=agent_id,
            calculation_timestamp=datetime.now(),
            synergy_scores=synergy_dict,
            top_synergies=top_synergies,
            synergy_insights=synergy_insights,
            improvement_recommendations=improvement_recommendations
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get virtue synergies: {str(e)}")

@app.get("/api/v1/virtue-definitions", response_model=List[Dict])
async def get_virtue_definitions(
    category: Optional[VirtueCategory] = Query(None),
    agent_context = Depends(get_current_agent)
) -> List[Dict]:
    """
    Get Thomistic virtue definitions
    
    Returns complete virtue definitions including integral parts,
    Thomistic sources, and relationship information.
    """
    try:
        virtue_registry = ThomisticVirtueRegistry()
        definitions = []
        
        for virtue_type, definition in virtue_registry.virtue_definitions.items():
            if category is None or definition.category == category:
                def_dict = {
                    "virtue_type": virtue_type.value,
                    "category": definition.category.value,
                    "latin_name": definition.latin_name,
                    "english_name": definition.english_name,
                    "definition": definition.definition,
                    "thomistic_source": definition.thomistic_source,
                    "governing_faculty": definition.governing_faculty,
                    "object_formal": definition.object_formal,
                    "mean_between": definition.mean_between,
                    "integral_parts": definition.integral_parts,
                    "subjective_parts": definition.subjective_parts,
                    "potential_parts": definition.potential_parts,
                    "connected_virtues": [v.value for v in definition.connected_virtues],
                    "prerequisites": [v.value for v in definition.prerequisites]
                }
                definitions.append(def_dict)
        
        return definitions
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get virtue definitions: {str(e)}")

@app.get("/api/v1/virtue-relationships", response_model=List[Dict])
async def get_virtue_relationships(
    virtue_type: Optional[VirtueType] = Query(None),
    agent_context = Depends(get_current_agent)
) -> List[Dict]:
    """
    Get virtue relationship mappings
    
    Returns hierarchical and interaction relationships between virtues
    based on Thomistic principles.
    """
    try:
        virtue_registry = ThomisticVirtueRegistry()
        relationships = []
        
        for relationship in virtue_registry.virtue_hierarchy.relationships:
            if virtue_type is None or relationship.primary_virtue == virtue_type or relationship.secondary_virtue == virtue_type:
                rel_dict = {
                    "primary_virtue": relationship.primary_virtue.value,
                    "secondary_virtue": relationship.secondary_virtue.value,
                    "relationship_type": relationship.relationship_type,
                    "strength": relationship.strength,
                    "thomistic_basis": relationship.thomistic_basis
                }
                relationships.append(rel_dict)
        
        return relationships
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get virtue relationships: {str(e)}")

@app.get("/api/v1/virtue-trends/{agent_id}", response_model=Dict)
async def get_virtue_development_trends(
    agent_id: str,
    time_period_days: int = Query(default=90, ge=7, le=365),
    granularity: str = Query(default="week", regex="^(day|week|month)$"),
    agent_context = Depends(get_current_agent)
) -> Dict:
    """
    Get virtue development trends over time
    
    Provides historical analysis of virtue development with
    configurable time periods and granularity.
    """
    try:
        # Validate agent access
        if agent_id != agent_context["agent_id"] and "admin" not in agent_context.get("permissions", []):
            raise HTTPException(status_code=403, detail="Insufficient permissions")
        
        db_service = VirtueTrackingDatabaseService()
        trends = await db_service.get_virtue_development_trends(
            agent_id=agent_id,
            time_period_days=time_period_days,
            granularity=granularity
        )
        
        # Process trends data for response
        processed_trends = {}
        for virtue_type in VirtueType:
            virtue_trends = [t for t in trends if t["virtue_type"] == virtue_type.value]
            if virtue_trends:
                processed_trends[virtue_type.value] = {
                    "trend_data": virtue_trends,
                    "overall_direction": calculate_trend_direction(virtue_trends),
                    "growth_rate": calculate_growth_rate(virtue_trends),
                    "stability_score": calculate_stability_score(virtue_trends)
                }
        
        return {
            "agent_id": agent_id,
            "time_period_days": time_period_days,
            "granularity": granularity,
            "trends": processed_trends,
            "summary": generate_trends_summary(processed_trends)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get virtue trends: {str(e)}")

# Health and status endpoints
@app.get("/api/v1/health")
async def health_check():
    """System health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.now(),
        "version": "1.0.0",
        "components": {
            "database": "healthy",
            "calculation_engine": "healthy",
            "virtue_registry": "healthy"
        }
    }

@app.get("/api/v1/metrics")
async def get_system_metrics(agent_context = Depends(get_current_agent)):
    """Get system performance metrics"""
    if "admin" not in agent_context.get("permissions", []):
        raise HTTPException(status_code=403, detail="Admin access required")
    
    try:
        db_service = VirtueTrackingDatabaseService()
        metrics = await db_service.get_system_metrics()
        
        return {
            "timestamp": datetime.now(),
            "metrics": metrics,
            "active_agents": await db_service.count_active_agents(),
            "total_virtue_instances": await db_service.count_virtue_instances(),
            "calculations_per_hour": await db_service.get_calculation_rate()
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get system metrics: {str(e)}")

# Helper functions for API endpoints
async def calculate_virtue_development_rate(agent_id: str, virtue_type: VirtueType, time_window_days: int) -> float:
    """Calculate rate of virtue development over time"""
    db_service = VirtueTrackingDatabaseService()
    historical_strengths = await db_service.get_historical_virtue_strengths(
        agent_id=agent_id,
        virtue_type=virtue_type,
        time_window_days=time_window_days
    )
    
    if len(historical_strengths) < 2:
        return 0.0
    
    # Calculate linear regression slope as development rate
    from scipy import stats
    x_values = [(datetime.now() - strength["timestamp"]).days for strength in historical_strengths]
    y_values = [strength["calculated_strength"] for strength in historical_strengths]
    
    slope, intercept, r_value, p_value, std_err = stats.linregress(x_values, y_values)
    return slope

def calculate_virtue_integration_score(virtue_strengths: Dict[VirtueType, float], virtue_interactions: Dict[str, float]) -> float:
    """Calculate how well virtues are integrated and working together"""
    if not virtue_strengths:
        return 0.0
    
    # Base integration from average virtue strength
    average_strength = sum(virtue_strengths.values()) / len(virtue_strengths)
    
    # Bonus from virtue interactions
    if virtue_interactions:
        average_synergy = sum(virtue_interactions.values()) / len(virtue_interactions)
        integration_bonus = average_synergy * 0.3
    else:
        integration_bonus = 0.0
    
    # Penalty for large variance in virtue strengths (unbalanced development)
    variance_penalty = 0.0
    if len(virtue_strengths) > 1:
        strength_values = list(virtue_strengths.values())
        mean_strength = sum(strength_values) / len(strength_values)
        variance = sum((v - mean_strength) ** 2 for v in strength_values) / len(strength_values)
        variance_penalty = variance * 0.2
    
    integration_score = average_strength + integration_bonus - variance_penalty
    return max(0.0, min(1.0, integration_score))

def generate_moral_character_assessment(
    virtue_strengths: Dict[VirtueType, float],
    dominant_virtues: List[VirtueType],
    developing_virtues: List[VirtueType],
    integration_score: float
) -> str:
    """Generate narrative assessment of moral character"""
    
    # Determine overall character level
    average_strength = sum(virtue_strengths.values()) / len(virtue_strengths) if virtue_strengths else 0.0
    
    if average_strength >= 0.8:
        character_level = "Highly Virtuous"
    elif average_strength >= 0.6:
        character_level = "Developing Virtue"
    elif average_strength >= 0.4:
        character_level = "Beginning Virtue Formation"
    else:
        character_level = "Early Moral Development"
    
    # Highlight dominant virtues
    dominant_text = ""
    if dominant_virtues:
        virtue_names = [virtue.value.replace('_', ' ').title() for virtue in dominant_virtues]
        dominant_text = f"Shows particular strength in {', '.join(virtue_names)}. "
    
    # Note developing areas
    developing_text = ""
    if developing_virtues:
        virtue_names = [virtue.value.replace('_', ' ').title() for virtue in developing_virtues]
        developing_text = f"Currently developing {', '.join(virtue_names)}. "
    
    # Integration assessment
    if integration_score >= 0.8:
        integration_text = "Demonstrates excellent integration and harmony between virtues."
    elif integration_score >= 0.6:
        integration_text = "Shows good coordination between different virtues."
    else:
        integration_text = "Virtue development could benefit from better integration and balance."
    
    return f"{character_level}. {dominant_text}{developing_text}{integration_text}"

async def get_current_virtue_strengths(agent_id: str) -> Dict[VirtueType, float]:
    """Get current virtue strengths for an agent"""
    db_service = VirtueTrackingDatabaseService()
    latest_profile = await db_service.get_latest_virtue_profile(agent_id)
    
    if latest_profile and latest_profile.virtue_strengths:
        return latest_profile.virtue_strengths
    
    # If no profile exists, calculate strengths
    virtue_registry = ThomisticVirtueRegistry()
    strength_calculator = VirtueStrengthCalculator(virtue_registry)
    
    virtue_strengths = {}
    for virtue_type in VirtueType:
        recent_demos = await db_service.get_virtue_instances(
            agent_id=agent_id,
            virtue_type=virtue_type,
            start_date=datetime.now() - timedelta(days=30)
        )
        strength = strength_calculator.measure_virtue_strength(
            virtue_type=virtue_type,
            recent_demonstrations=recent_demos,
            time_window_days=30
        )
        virtue_strengths[virtue_type] = strength
    
    return virtue_strengths

def generate_synergy_insights(synergy_scores: Dict[str, float], virtue_strengths: Dict[VirtueType, float]) -> List[str]:
    """Generate insights about virtue synergies"""
    insights = []
    
    # Find highest synergy pairs
    sorted_synergies = sorted(synergy_scores.items(), key=lambda x: x[1], reverse=True)
    
    if sorted_synergies:
        best_pair, best_score = sorted_synergies[0]
        insights.append(f"Strongest virtue synergy is between {best_pair.replace(',', ' and ')} (score: {best_score:.2f})")
    
    # Identify theological virtue harmony
    theological_pairs = [pair for pair in synergy_scores.keys() if 
                        any(virtue in pair for virtue in ['fides', 'spes', 'caritas'])]
    if theological_pairs:
        theological_scores = [synergy_scores[pair] for pair in theological_pairs]
        avg_theological = sum(theological_scores) / len(theological_scores)
        insights.append(f"Theological virtues show {avg_theological:.2f} average synergy")
    
    # Note prudence governance
    prudence_pairs = [pair for pair in synergy_scores.keys() if 'prudentia' in pair]
    if prudence_pairs:
        prudence_scores = [synergy_scores[pair] for pair in prudence_pairs]
        avg_prudence = sum(prudence_scores) / len(prudence_scores)
        if avg_prudence > 0.7:
            insights.append("Prudence is effectively governing other moral virtues")
        else:
            insights.append("Prudence development could enhance overall virtue coordination")
    
    return insights

def generate_improvement_recommendations(synergy_scores: Dict[str, float], virtue_strengths: Dict[VirtueType, float]) -> List[str]:
    """Generate recommendations for improving virtue development"""
    recommendations = []
    
    # Find weakest synergies
    sorted_synergies = sorted(synergy_scores.items(), key=lambda x: x[1])
    
    if sorted_synergies:
        weakest_pairs = [pair for pair, score in sorted_synergies[:3] if score < 0.5]
        for pair in weakest_pairs:
            recommendations.append(f"Focus on integrating {pair.replace(',', ' and ')} through related practices")
    
    # Recommend based on virtue imbalances
    if virtue_strengths:
        virtue_items = list(virtue_strengths.items())
        virtue_items.sort(key=lambda x: x[1])
        
        # Recommend strengthening weakest virtues
        weak_virtues = [virtue for virtue, strength in virtue_items[:2] if strength < 0.5]
        for virtue in weak_virtues:
            recommendations.append(f"Strengthen {virtue.value} through focused practice and attention")
        
        # Recommend balancing if there's high variance
        strengths = [strength for _, strength in virtue_items]
        if len(strengths) > 1:
            variance = sum((s - sum(strengths)/len(strengths))**2 for s in strengths) / len(strengths)
            if variance > 0.1:
                recommendations.append("Work on balancing virtue development for better integration")
    
    return recommendations

def calculate_trend_direction(trend_data: List[Dict]) -> str:
    """Calculate overall direction of virtue trend"""
    if len(trend_data) < 2:
        return "insufficient_data"
    
    # Simple slope calculation
    first_value = trend_data[0]["avg_strength"]
    last_value = trend_data[-1]["avg_strength"]
    
    change = last_value - first_value
    if change > 0.1:
        return "improving"
    elif change < -0.1:
        return "declining"
    else:
        return "stable"

def calculate_growth_rate(trend_data: List[Dict]) -> float:
    """Calculate growth rate from trend data"""
    if len(trend_data) < 2:
        return 0.0
    
    first_value = trend_data[0]["avg_strength"]
    last_value = trend_data[-1]["avg_strength"]
    time_periods = len(trend_data)
    
    return (last_value - first_value) / time_periods

def calculate_stability_score(trend_data: List[Dict]) -> float:
    """Calculate stability score (inverse of variance)"""
    if len(trend_data) < 2:
        return 0.5
    
    values = [data["avg_strength"] for data in trend_data]
    mean_value = sum(values) / len(values)
    variance = sum((v - mean_value) ** 2 for v in values) / len(values)
    
    return 1.0 / (1.0 + variance)

def generate_trends_summary(trends: Dict) -> str:
    """Generate summary of virtue development trends"""
    if not trends:
        return "No trend data available"
    
    improving_count = sum(1 for trend in trends.values() if trend["overall_direction"] == "improving")
    stable_count = sum(1 for trend in trends.values() if trend["overall_direction"] == "stable")
    declining_count = sum(1 for trend in trends.values() if trend["overall_direction"] == "declining")
    
    total_virtues = len(trends)
    
    if improving_count > total_virtues * 0.6:
        return f"Strong virtue development: {improving_count}/{total_virtues} virtues improving"
    elif stable_count > total_virtues * 0.6:
        return f"Stable virtue maintenance: {stable_count}/{total_virtues} virtues stable"
    else:
        return f"Mixed development pattern: {improving_count} improving, {stable_count} stable, {declining_count} declining"
