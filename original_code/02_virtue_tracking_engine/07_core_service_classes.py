import asyncio
import asyncpg
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
import json
import logging
from dataclasses import asdict

class VirtueTrackingDatabaseService:
    """Database service for virtue tracking operations"""
    
    def __init__(self, connection_pool: asyncpg.Pool):
        self.pool = connection_pool
        self.logger = logging.getLogger(__name__)
    
    async def create_virtue_instance(self, agent_id: str, virtue_instance: VirtueInstance) -> VirtueInstance:
        """Store new virtue instance in database"""
        async with self.pool.acquire() as conn:
            try:
                query = """
                INSERT INTO virtue_instances (
                    id, agent_id, virtue_type, demonstration_context, 
                    strength_measurement, confidence_level, timestamp,
                    contributing_factors, circumstantial_modifiers, validation_sources
                ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10)
                RETURNING *
                """
                
                result = await conn.fetchrow(
                    query,
                    virtue_instance.id,
                    agent_id,
                    virtue_instance.virtue_type.value,
                    virtue_instance.demonstration_context,
                    virtue_instance.strength_measurement,
                    virtue_instance.confidence_level,
                    virtue_instance.timestamp,
                    json.dumps(virtue_instance.contributing_factors),
                    json.dumps(virtue_instance.circumstantial_modifiers),
                    virtue_instance.validation_sources
                )
                
                self.logger.info(f"Created virtue instance {virtue_instance.id} for agent {agent_id}")
                return self._row_to_virtue_instance(result)
                
            except Exception as e:
                self.logger.error(f"Failed to create virtue instance: {e}")
                raise
    
    async def get_virtue_instances(
        self,
        agent_id: str,
        virtue_type: Optional[VirtueType] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        min_strength: Optional[float] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[VirtueInstance]:
        """Retrieve virtue instances with filtering"""
        async with self.pool.acquire() as conn:
            try:
                # Build dynamic query
                where_conditions = ["agent_id = $1"]
                params = [agent_id]
                param_count = 1
                
                if virtue_type:
                    param_count += 1
                    where_conditions.append(f"virtue_type = ${param_count}")
                    params.append(virtue_type.value)
                
                if start_date:
                    param_count += 1
                    where_conditions.append(f"timestamp >= ${param_count}")
                    params.append(start_date)
                
                if end_date:
                    param_count += 1
                    where_conditions.append(f"timestamp <= ${param_count}")
                    params.append(end_date)
                
                if min_strength is not None:
                    param_count += 1
                    where_conditions.append(f"strength_measurement >= ${param_count}")
                    params.append(min_strength)
                
                query = f"""
                SELECT * FROM virtue_instances 
                WHERE {' AND '.join(where_conditions)}
                ORDER BY timestamp DESC
                LIMIT ${param_count + 1} OFFSET ${param_count + 2}
                """
                
                params.extend([limit, offset])
                results = await conn.fetch(query, *params)
                
                return [self._row_to_virtue_instance(row) for row in results]
                
            except Exception as e:
                self.logger.error(f"Failed to get virtue instances: {e}")
                raise
    
    async def store_virtue_strength_calculation(
        self,
        agent_id: str,
        virtue_type: VirtueType,
        calculated_strength: float,
        contributing_instances: List[str],
        calculation_method: str,
        calculation_parameters: Dict[str, Any]
    ) -> str:
        """Store virtue strength calculation result"""
        async with self.pool.acquire() as conn:
            try:
                calculation_id = str(uuid.uuid4())
                query = """
                INSERT INTO virtue_strength_calculations (
                    id, agent_id, virtue_type, calculation_timestamp,
                    calculated_strength, contributing_instances, calculation_method,
                    calculation_parameters
                ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
                """
                
                await conn.execute(
                    query,
                    calculation_id,
                    agent_id,
                    virtue_type.value,
                    datetime.now(),
                    calculated_strength,
                    contributing_instances,
                    calculation_method,
                    json.dumps(calculation_parameters)
                )
                
                self.logger.info(f"Stored virtue strength calculation {calculation_id}")
                return calculation_id
                
            except Exception as e:
                self.logger.error(f"Failed to store virtue strength calculation: {e}")
                raise
    
    async def store_virtue_profile(self, profile: VirtueProfile) -> str:
        """Store complete virtue profile"""
        async with self.pool.acquire() as conn:
            try:
                profile_id = str(uuid.uuid4())
                query = """
                INSERT INTO virtue_profiles (
                    id, agent_id, assessment_timestamp, virtue_strengths,
                    virtue_development_rates, virtue_interactions, dominant_virtues,
                    developing_virtues, virtue_integration_score, moral_character_assessment
                ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10)
                """
                
                await conn.execute(
                    query,
                    profile_id,
                    profile.agent_id,
                    profile.assessment_timestamp,
                    json.dumps({k.value: v for k, v in profile.virtue_strengths.items()}),
                    json.dumps({k.value: v for k, v in profile.virtue_development_rates.items()}) if profile.virtue_development_rates else None,
                    json.dumps(profile.virtue_interactions) if profile.virtue_interactions else None,
                    [v.value for v in profile.dominant_virtues],
                    [v.value for v in profile.developing_virtues],
                    profile.virtue_integration_score,
                    profile.moral_character_assessment
                )
                
                self.logger.info(f"Stored virtue profile {profile_id} for agent {profile.agent_id}")
                return profile_id
                
            except Exception as e:
                self.logger.error(f"Failed to store virtue profile: {e}")
                raise
    
    async def get_latest_virtue_profile(self, agent_id: str) -> Optional[VirtueProfile]:
        """Get most recent virtue profile for agent"""
        async with self.pool.acquire() as conn:
            try:
                query = """
                SELECT * FROM virtue_profiles 
                WHERE agent_id = $1 
                ORDER BY assessment_timestamp DESC 
                LIMIT 1
                """
                
                result = await conn.fetchrow(query, agent_id)
                
                if result:
                    return self._row_to_virtue_profile(result)
                return None
                
            except Exception as e:
                self.logger.error(f"Failed to get latest virtue profile: {e}")
                raise
    
    async def get_virtue_development_trends(
        self,
        agent_id: str,
        time_period_days: int,
        granularity: str
    ) -> List[Dict]:
        """Get virtue development trends over time"""
        async with self.pool.acquire() as conn:
            try:
                # Map granularity to PostgreSQL date_trunc parameter
                granularity_map = {"day": "day", "week": "week", "month": "month"}
                trunc_param = granularity_map.get(granularity, "week")
                
                query = f"""
                SELECT 
                    virtue_type,
                    DATE_TRUNC('{trunc_param}', calculation_timestamp) AS period,
                    AVG(calculated_strength) AS avg_strength,
                    COUNT(*) AS measurement_count,
                    STDDEV(calculated_strength) AS strength_variance
                FROM virtue_strength_calculations
                WHERE agent_id = $1 
                AND calculation_timestamp >= $2
                GROUP BY virtue_type, DATE_TRUNC('{trunc_param}', calculation_timestamp)
                ORDER BY virtue_type, period
                """
                
                start_date = datetime.now() - timedelta(days=time_period_days)
                results = await conn.fetch(query, agent_id, start_date)
                
                return [dict(row) for row in results]
                
            except Exception as e:
                self.logger.error(f"Failed to get virtue development trends: {e}")
                raise
    
    async def get_historical_virtue_strengths(
        self,
        agent_id: str,
        virtue_type: VirtueType,
        time_window_days: int
    ) -> List[Dict]:
        """Get historical virtue strength calculations"""
        async with self.pool.acquire() as conn:
            try:
                query = """
                SELECT calculation_timestamp, calculated_strength, calculation_method
                FROM virtue_strength_calculations
                WHERE agent_id = $1 AND virtue_type = $2
                AND calculation_timestamp >= $3
                ORDER BY calculation_timestamp ASC
                """
                
                start_date = datetime.now() - timedelta(days=time_window_days)
                results = await conn.fetch(query, agent_id, virtue_type.value, start_date)
                
                return [{"timestamp": row["calculation_timestamp"], 
                        "calculated_strength": row["calculated_strength"],
                        "calculation_method": row["calculation_method"]} for row in results]
                
            except Exception as e:
                self.logger.error(f"Failed to get historical virtue strengths: {e}")
                raise
    
    async def get_system_metrics(self) -> Dict[str, Any]:
        """Get system performance metrics"""
        async with self.pool.acquire() as conn:
            try:
                metrics = {}
                
                # Total virtue instances
                result = await conn.fetchval("SELECT COUNT(*) FROM virtue_instances")
                metrics["total_virtue_instances"] = result
                
                # Recent calculations (last 24 hours)
                yesterday = datetime.now() - timedelta(days=1)
                result = await conn.fetchval(
                    "SELECT COUNT(*) FROM virtue_strength_calculations WHERE calculation_timestamp >= $1",
                    yesterday
                )
                metrics["calculations_last_24h"] = result
                
                # Active agents (with activity in last 7 days)
                week_ago = datetime.now() - timedelta(days=7)
                result = await conn.fetchval(
                    "SELECT COUNT(DISTINCT agent_id) FROM virtue_instances WHERE timestamp >= $1",
                    week_ago
                )
                metrics["active_agents_last_7d"] = result
                
                # Average virtue strengths by type
                query = """
                SELECT virtue_type, AVG(calculated_strength) AS avg_strength
                FROM virtue_strength_calculations
                WHERE calculation_timestamp >= $1
                GROUP BY virtue_type
                """
                results = await conn.fetch(query, week_ago)
                metrics["avg_virtue_strengths"] = {row["virtue_type"]: row["avg_strength"] for row in results}
                
                return metrics
                
            except Exception as e:
                self.logger.error(f"Failed to get system metrics: {e}")
                raise
    
    async def count_active_agents(self) -> int:
        """Count currently active agents"""
        async with self.pool.acquire() as conn:
            try:
                query = "SELECT COUNT(*) FROM ai_agents WHERE is_active = true"
                result = await conn.fetchval(query)
                return result
            except Exception as e:
                self.logger.error(f"Failed to count active agents: {e}")
                raise
    
    async def count_virtue_instances(self) -> int:
        """Count total virtue instances"""
        async with self.pool.acquire() as conn:
            try:
                query = "SELECT COUNT(*) FROM virtue_instances"
                result = await conn.fetchval(query)
                return result
            except Exception as e:
                self.logger.error(f"Failed to count virtue instances: {e}")
                raise
    
    async def get_calculation_rate(self) -> float:
        """Get calculations per hour rate"""
        async with self.pool.acquire() as conn:
            try:
                hour_ago = datetime.now() - timedelta(hours=1)
                query = "SELECT COUNT(*) FROM virtue_strength_calculations WHERE calculation_timestamp >= $1"
                result = await conn.fetchval(query, hour_ago)
                return float(result)
            except Exception as e:
                self.logger.error(f"Failed to get calculation rate: {e}")
                raise
    
    def _row_to_virtue_instance(self, row) -> VirtueInstance:
        """Convert database row to VirtueInstance object"""
        return VirtueInstance(
            id=row["id"],
            virtue_type=VirtueType(row["virtue_type"]),
            demonstration_context=row["demonstration_context"],
            strength_measurement=row["strength_measurement"],
            confidence_level=row["confidence_level"],
            timestamp=row["timestamp"],
            contributing_factors=json.loads(row["contributing_factors"]) if row["contributing_factors"] else {},
            circumstantial_modifiers=json.loads(row["circumstantial_modifiers"]) if row["circumstantial_modifiers"] else {},
            validation_sources=row["validation_sources"] or []
        )
    
    def _row_to_virtue_profile(self, row) -> VirtueProfile:
        """Convert database row to VirtueProfile object"""
        virtue_strengths = {VirtueType(k): v for k, v in json.loads(row["virtue_strengths"]).items()}
        virtue_development_rates = None
        if row["virtue_development_rates"]:
            virtue_development_rates = {VirtueType(k): v for k, v in json.loads(row["virtue_development_rates"]).items()}
        
        return VirtueProfile(
            agent_id=row["agent_id"],
            assessment_timestamp=row["assessment_timestamp"],
            virtue_strengths=virtue_strengths,
            virtue_development_rates=virtue_development_rates,
            virtue_interactions=json.loads(row["virtue_interactions"]) if row["virtue_interactions"] else None,
            dominant_virtues=[VirtueType(v) for v in row["dominant_virtues"]],
            developing_virtues=[VirtueType(v) for v in row["developing_virtues"]],
            virtue_integration_score=row["virtue_integration_score"],
            moral_character_assessment=row["moral_character_assessment"]
        )

class VirtueCalculationService:
    """Service for managing virtue calculations and scheduling"""
    
    def __init__(self, db_service: VirtueTrackingDatabaseService, virtue_registry: ThomisticVirtueRegistry):
        self.db_service = db_service
        self.virtue_registry = virtue_registry
        self.strength_calculator = VirtueStrengthCalculator(virtue_registry)
        self.interaction_calculator = VirtueInteractionCalculator(virtue_registry)
        self.logger = logging.getLogger(__name__)
        self.calculation_queue = asyncio.Queue()
        self.background_task = None
    
    async def start_background_processing(self):
        """Start background task for processing calculations"""
        if self.background_task is None or self.background_task.done():
            self.background_task = asyncio.create_task(self._process_calculation_queue())
            self.logger.info("Started background calculation processing")
    
    async def stop_background_processing(self):
        """Stop background calculation processing"""
        if self.background_task and not self.background_task.done():
            self.background_task.cancel()
            try:
                await self.background_task
            except asyncio.CancelledError:
                pass
            self.logger.info("Stopped background calculation processing")
    
    async def schedule_strength_recalculation(self, agent_id: str, virtue_type: VirtueType):
        """Schedule virtue strength recalculation"""
        calculation_request = {
            "type": "strength_calculation",
            "agent_id": agent_id,
            "virtue_type": virtue_type,
            "timestamp": datetime.now()
        }
        await self.calculation_queue.put(calculation_request)
        self.logger.debug(f"Scheduled strength recalculation for {agent_id}, {virtue_type.value}")
    
    async def schedule_profile_update(self, agent_id: str):
        """Schedule complete virtue profile update"""
        calculation_request = {
            "type": "profile_update",
            "agent_id": agent_id,
            "timestamp": datetime.now()
        }
        await self.calculation_queue.put(calculation_request)
        self.logger.debug(f"Scheduled profile update for {agent_id}")
    
    async def _process_calculation_queue(self):
        """Background task to process calculation requests"""
        while True:
            try:
                # Wait for calculation request
                request = await self.calculation_queue.get()
                
                if request["type"] == "strength_calculation":
                    await self._process_strength_calculation(request)
                elif request["type"] == "profile_update":
                    await self._process_profile_update(request)
                
                self.calculation_queue.task_done()
                
                # Small delay to prevent overwhelming the system
                await asyncio.sleep(0.1)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Error processing calculation queue: {e}")
                await asyncio.sleep(1)  # Wait before retrying
    
    async def _process_strength_calculation(self, request: Dict):
        """Process individual strength calculation"""
        try:
            agent_id = request["agent_id"]
            virtue_type = request["virtue_type"]
            
            # Get recent demonstrations
            recent_demonstrations = await self.db_service.get_virtue_instances(
                agent_id=agent_id,
                virtue_type=virtue_type,
                start_date=datetime.now() - timedelta(days=30)
            )
            
            # Calculate strength
            calculated_strength = self.strength_calculator.measure_virtue_strength(
                virtue_type=virtue_type,
                recent_demonstrations=recent_demonstrations,
                time_window_days=30
            )
            
            # Store result
            await self.db_service.store_virtue_strength_calculation(
                agent_id=agent_id,
                virtue_type=virtue_type,
                calculated_strength=calculated_strength,
                contributing_instances=[demo.id for demo in recent_demonstrations],
                calculation_method="background_automatic",
                calculation_parameters={"time_window_days": 30}
            )
            
            self.logger.debug(f"Completed strength calculation for {agent_id}, {virtue_type.value}: {calculated_strength:.3f}")
            
        except Exception as e:
            self.logger.error(f"Failed to process strength calculation: {e}")
    
    async def _process_profile_update(self, request: Dict):
        """Process complete profile update"""
        try:
            agent_id = request["agent_id"]
            
            # Calculate all virtue strengths
            virtue_strengths = {}
            for virtue_type in VirtueType:
                recent_demos = await self.db_service.get_virtue_instances(
                    agent_id=agent_id,
                    virtue_type=virtue_type,
                    start_date=datetime.now() - timedelta(days=30)
                )
                
                strength = self.strength_calculator.measure_virtue_strength(
                    virtue_type=virtue_type,
                    recent_demonstrations=recent_demos,
                    time_window_days=30
                )
                virtue_strengths[virtue_type] = strength
            
            # Calculate virtue interactions
            virtue_interactions = self.interaction_calculator.calculate_virtue_synergy(virtue_strengths)
            interaction_dict = {f"{v1.value},{v2.value}": score for (v1, v2), score in virtue_interactions.items()}
            
            # Determine dominant and developing virtues
            sorted_virtues = sorted(virtue_strengths.items(), key=lambda x: x[1], reverse=True)
            dominant_virtues = [virtue for virtue, strength in sorted_virtues[:3] if strength > 0.7]
            developing_virtues = [virtue for virtue, strength in sorted_virtues if 0.3 <= strength <= 0.6]
            
            # Calculate integration score
            virtue_integration_score = calculate_virtue_integration_score(virtue_strengths, interaction_dict)
            
            # Generate character assessment
            moral_character_assessment = generate_moral_character_assessment(
                virtue_strengths, dominant_virtues, developing_virtues, virtue_integration_score
            )
            
            # Create and store profile
            profile = VirtueProfile(
                agent_id=agent_id,
                assessment_timestamp=datetime.now(),
                virtue_strengths=virtue_strengths,
                virtue_development_rates=None,
                virtue_interactions=interaction_dict,
                dominant_virtues=dominant_virtues,
                developing_virtues=developing_virtues,
                virtue_integration_score=virtue_integration_score,
                moral_character_assessment=moral_character_assessment
            )
            
            await self.db_service.store_virtue_profile(profile)
            
            self.logger.debug(f"Completed profile update for {agent_id}")
            
        except Exception as e:
            self.logger.error(f"Failed to process profile update: {e}")

class VirtueAnalyticsService:
    """Service for advanced virtue analytics and insights"""
    
    def __init__(self, db_service: VirtueTrackingDatabaseService, virtue_registry: ThomisticVirtueRegistry):
        self.db_service = db_service
        self.virtue_registry = virtue_registry
        self.logger = logging.getLogger(__name__)
    
    async def generate_virtue_insights(self, agent_id: str, time_period_days: int = 90) -> Dict[str, Any]:
        """Generate comprehensive virtue development insights"""
        try:
            insights = {}
            
            # Get latest profile
            latest_profile = await self.db_service.get_latest_virtue_profile(agent_id)
            if not latest_profile:
                return {"error": "No virtue profile found for agent"}
            
            # Analyze virtue development patterns
            insights["development_patterns"] = await self._analyze_development_patterns(agent_id, time_period_days)
            
            # Identify virtue clustering
            insights["virtue_clusters"] = await self._identify_virtue_clusters(latest_profile)
            
            # Generate improvement recommendations
            insights["improvement_recommendations"] = await self._generate_improvement_recommendations(
                agent_id, latest_profile, time_period_days
            )
            
            # Predict virtue development trajectory
            insights["development_predictions"] = await self._predict_virtue_development(agent_id, time_period_days)
            
            # Compare to virtue ideals
            insights["thomistic_comparison"] = await self._compare_to_thomistic_ideals(latest_profile)
            
            return insights
            
        except Exception as e:
            self.logger.error(f"Failed to generate virtue insights: {e}")
            raise
    
    async def _analyze_development_patterns(self, agent_id: str, time_period_days: int) -> Dict[str, Any]:
        """Analyze patterns in virtue development over time"""
        trends = await self.db_service.get_virtue_development_trends(
            agent_id=agent_id,
            time_period_days=time_period_days,
            granularity="week"
        )
        
        patterns = {}
        
        # Group trends by virtue
        virtue_trends = {}
        for trend in trends:
            virtue_type = trend["virtue_type"]
            if virtue_type not in virtue_trends:
                virtue_trends[virtue_type] = []
            virtue_trends[virtue_type].append(trend)
        
        # Analyze each virtue's pattern
        for virtue_type, trend_data in virtue_trends.items():
            if len(trend_data) >= 3:  # Need minimum data for pattern analysis
                # Calculate trend metrics
                values = [t["avg_strength"] for t in trend_data]
                
                # Growth rate
                growth_rate = (values[-1] - values[0]) / len(values)
                
                # Volatility (coefficient of variation)
                mean_value = sum(values) / len(values)
                variance = sum((v - mean_value) ** 2 for v in values) / len(values)
                volatility = (variance ** 0.5) / mean_value if mean_value > 0 else 0
                
                # Trend direction
                if growth_rate > 0.02:
                    direction = "improving"
                elif growth_rate < -0.02:
                    direction = "declining"
                else:
                    direction = "stable"
                
                patterns[virtue_type] = {
                    "direction": direction,
                    "growth_rate": growth_rate,
                    "volatility": volatility,
                    "current_level": values[-1],
                    "consistency": 1.0 - min(1.0, volatility)
                }
        
        return patterns
    
    async def _identify_virtue_clusters(self, profile: VirtueProfile) -> Dict[str, List[str]]:
        """Identify clusters of related virtues based on strength patterns"""
        virtue_strengths = profile.virtue_strengths
        
        # Simple clustering based on strength levels
        clusters = {
            "strong": [],      # > 0.7
            "developing": [],  # 0.4 - 0.7
            "emerging": [],    # 0.2 - 0.4
            "nascent": []      # < 0.2
        }
        
        for virtue, strength in virtue_strengths.items():
            if strength > 0.7:
                clusters["strong"].append(virtue.value)
            elif strength > 0.4:
                clusters["developing"].append(virtue.value)
            elif strength > 0.2:
                clusters["emerging"].append(virtue.value)
            else:
                clusters["nascent"].append(virtue.value)
        
        return clusters
    
    async def _generate_improvement_recommendations(
        self, 
        agent_id: str, 
        profile: VirtueProfile, 
        time_period_days: int
    ) -> List[Dict[str, str]]:
        """Generate specific recommendations for virtue improvement"""
        recommendations = []
        
        # Get development patterns
        patterns = await self._analyze_development_patterns(agent_id, time_period_days)
        
        # Recommend based on weak areas
        weak_virtues = [virtue for virtue, strength in profile.virtue_strengths.items() if strength < 0.4]
        for virtue in weak_virtues:
            virtue_def = self.virtue_registry.get_virtue_definition(virtue)
            recommendation = {
                "type": "strengthen_weak",
                "virtue": virtue.value,
                "priority": "high",
                "description": f"Focus on developing {virtue_def.english_name} through {virtue_def.integral_parts[0] if virtue_def.integral_parts else 'practice'}",
                "thomistic_basis": virtue_def.thomistic_source
            }
            recommendations.append(recommendation)
        
        # Recommend based on declining trends
        for virtue_type, pattern in patterns.items():
            if pattern["direction"] == "declining":
                recommendation = {
                    "type": "reverse_decline",
                    "virtue": virtue_type,
                    "priority": "medium",
                    "description": f"Address declining trend in {virtue_type} through renewed focus and practice",
                    "growth_rate": pattern["growth_rate"]
                }
                recommendations.append(recommendation)
        
        # Recommend based on virtue relationships
        if profile.virtue_interactions:
            weak_synergies = {pair: score for pair, score in profile.virtue_interactions.items() if score < 0.5}
            for pair, score in list(weak_synergies.items())[:2]:  # Top 2 weakest
                recommendation = {
                    "type": "improve_synergy",
                    "virtue_pair": pair,
                    "priority": "medium",
                    "description": f"Work on integrating {pair.replace(',', ' and ')} through complementary practices",
                    "synergy_score": score
                }
                recommendations.append(recommendation)
        
        return recommendations
    
    async def _predict_virtue_development(self, agent_id: str, time_period_days: int) -> Dict[str, Dict[str, float]]:
        """Predict future virtue development based on current trends"""
        patterns = await self._analyze_development_patterns(agent_id, time_period_days)
        
        predictions = {}
        
        for virtue_type, pattern in patterns.items():
            # Simple linear projection
            current_level = pattern["current_level"]
            growth_rate = pattern["growth_rate"]
            volatility = pattern["volatility"]
            
            # Project 30 days ahead
            projected_level = current_level + (growth_rate * 4)  # 4 weeks
            projected_level = max(0.0, min(1.0, projected_level))  # Clamp to valid range
            
            # Confidence based on volatility (lower volatility = higher confidence)
            confidence = max(0.3, 1.0 - volatility)
            
            predictions[virtue_type] = {
                "projected_level": projected_level,
                "confidence": confidence,
                "change_direction": pattern["direction"],
                "time_to_target": self._calculate_time_to_target(current_level, growth_rate, 0.8)
            }
        
        return predictions
    
    def _calculate_time_to_target(self, current_level: float, growth_rate: float, target_level: float) -> Optional[int]:
        """Calculate weeks to reach target level at current growth rate"""
        if growth_rate <= 0 or current_level >= target_level:
            return None
        
        weeks_needed = (target_level - current_level) / growth_rate
        return int(weeks_needed) if weeks_needed < 104 else None  # Cap at 2 years
    
    async def _compare_to_thomistic_ideals(self, profile: VirtueProfile) -> Dict[str, Any]:
        """Compare current virtue development to Thomistic ideals"""
        comparison = {}
        
        # Ideal virtue relationships according to Aquinas
        thomistic_ideals = {
            "prudence_governance": 0.85,  # Prudence should be strong to govern other virtues
            "theological_unity": 0.80,    # Theological virtues should be well-integrated
            "cardinal_balance": 0.75,     # Cardinal virtues should be balanced
            "virtue_integration": 0.80    # Overall integration should be high
        }
        
        virtue_strengths = profile.virtue_strengths
        
        # Check prudence governance
        prudence_strength = virtue_strengths.get(VirtueType.PRUDENTIA, 0.0)
        comparison["prudence_governance"] = {
            "current": prudence_strength,
            "ideal": thomistic_ideals["prudence_governance"],
            "gap": thomistic_ideals["prudence_governance"] - prudence_strength,
            "assessment": "Strong" if prudence_strength >= 0.7 else "Needs Development"
        }
        
        # Check theological virtue unity
        theological_virtues = [VirtueType.FIDES, VirtueType.SPES, VirtueType.CARITAS]
        theological_strengths = [virtue_strengths.get(v, 0.0) for v in theological_virtues]
        theological_average = sum(theological_strengths) / len(theological_strengths)
        theological_variance = sum((s - theological_average) ** 2 for s in theological_strengths) / len(theological_strengths)
        
        comparison["theological_unity"] = {
            "current": theological_average,
            "ideal": thomistic_ideals["theological_unity"],
            "variance": theological_variance,
            "assessment": "Unified" if theological_variance < 0.1 else "Needs Integration"
        }
        
        # Check cardinal virtue balance
        cardinal_virtues = [VirtueType.PRUDENTIA, VirtueType.IUSTITIA, VirtueType.FORTITUDO, VirtueType.TEMPERANTIA]
        cardinal_strengths = [virtue_strengths.get(v, 0.0) for v in cardinal_virtues]
        cardinal_average = sum(cardinal_strengths) / len(cardinal_strengths)
        cardinal_variance = sum((s - cardinal_average) ** 2 for s in cardinal_strengths) / len(cardinal_strengths)
        
        comparison["cardinal_balance"] = {
            "current": cardinal_average,
            "ideal": thomistic_ideals["cardinal_balance"],
            "variance": cardinal_variance,
            "assessment": "Balanced" if cardinal_variance < 0.1 else "Needs Balancing"
        }
        
        # Overall integration assessment
        comparison["virtue_integration"] = {
            "current": profile.virtue_integration_score,
            "ideal": thomistic_ideals["virtue_integration"],
            "gap": thomistic_ideals["virtue_integration"] - profile.virtue_integration_score,
            "assessment": profile.moral_character_assessment
        }
        
        return comparison

class VirtueEventProcessor:
    """Processes virtue-related events and triggers appropriate responses"""
    
    def __init__(self, calculation_service: VirtueCalculationService, analytics_service: VirtueAnalyticsService):
        self.calculation_service = calculation_service
        self.analytics_service = analytics_service
        self.logger = logging.getLogger(__name__)
        self.event_handlers = {
            "virtue_instance_created": self._handle_virtue_instance_created,
            "virtue_profile_requested": self._handle_virtue_profile_requested,
            "periodic_assessment": self._handle_periodic_assessment,
            "virtue_milestone_reached": self._handle_virtue_milestone_reached,
            "system_maintenance": self._handle_system_maintenance
        }
    
    async def process_event(self, event_type: str, event_data: Dict[str, Any]):
        """Process incoming virtue-related events"""
        try:
            handler = self.event_handlers.get(event_type)
            if handler:
                await handler(event_data)
                self.logger.debug(f"Processed event: {event_type}")
            else:
                self.logger.warning(f"No handler found for event type: {event_type}")
        except Exception as e:
            self.logger.error(f"Failed to process event {event_type}: {e}")
    
    async def _handle_virtue_instance_created(self, event_data: Dict[str, Any]):
        """Handle new virtue instance creation"""
        agent_id = event_data.get("agent_id")
        virtue_type = VirtueType(event_data.get("virtue_type"))
        
        # Schedule strength recalculation
        await self.calculation_service.schedule_strength_recalculation(agent_id, virtue_type)
        
        # Check if profile update is needed (every 10th instance)
        instance_count = event_data.get("instance_count", 0)
        if instance_count % 10 == 0:
            await self.calculation_service.schedule_profile_update(agent_id)
    
    async def _handle_virtue_profile_requested(self, event_data: Dict[str, Any]):
        """Handle virtue profile generation request"""
        agent_id = event_data.get("agent_id")
        await self.calculation_service.schedule_profile_update(agent_id)
    
    async def _handle_periodic_assessment(self, event_data: Dict[str, Any]):
        """Handle periodic virtue assessments"""
        agent_ids = event_data.get("agent_ids", [])
        for agent_id in agent_ids:
            await self.calculation_service.schedule_profile_update(agent_id)
    
    async def _handle_virtue_milestone_reached(self, event_data: Dict[str, Any]):
        """Handle virtue milestone achievements"""
        agent_id = event_data.get("agent_id")
        virtue_type = VirtueType(event_data.get("virtue_type"))
        milestone_level = event_data.get("milestone_level")
        
        self.logger.info(f"Agent {agent_id} reached {virtue_type.value} milestone: {milestone_level}")
        
        # Generate insights for milestone achievement
        insights = await self.analytics_service.generate_virtue_insights(agent_id)
        
        # Could trigger notifications or rewards here
        
    async def _handle_system_maintenance(self, event_data: Dict[str, Any]):
        """Handle system maintenance tasks"""
        maintenance_type = event_data.get("type")
        
        if maintenance_type == "cleanup_old_calculations":
            # Clean up old calculation records
            await self._cleanup_old_calculations()
        elif maintenance_type == "recalculate_all_profiles":
            # Recalculate all agent profiles
            await self._recalculate_all_profiles()
    
    async def _cleanup_old_calculations(self):
        """Clean up old calculation records"""
        # Implementation would remove calculations older than retention period
        self.logger.info("Cleaning up old calculation records")
    
    async def _recalculate_all_profiles(self):
        """Recalculate all agent profiles"""
        # Implementation would schedule profile updates for all active agents
        self.logger.info("Scheduling profile recalculation for all agents")

class VirtueValidationService:
    """Service for validating virtue measurements and ensuring theological accuracy"""
    
    def __init__(self, virtue_registry: ThomisticVirtueRegistry):
        self.virtue_registry = virtue_registry
        self.logger = logging.getLogger(__name__)
        self.validation_rules = self._initialize_validation_rules()
    
    def _initialize_validation_rules(self) -> Dict[str, Any]:
        """Initialize Thomistic validation rules"""
        return {
            "virtue_consistency": {
                # Prudence should generally be present when other cardinal virtues are strong
                "prudence_governance": {
                    "rule": "If any cardinal virtue > 0.8, prudence should be > 0.6",
                    "severity": "warning"
                },
                # Theological virtues should move together
                "theological_unity": {
                    "rule": "Theological virtues should not have variance > 0.3",
                    "severity": "warning"
                },
                # Virtues cannot exceed natural limits
                "natural_limits": {
                    "rule": "No virtue should increase by > 0.3 in single measurement",
                    "severity": "error"
                }
            },
            "thomistic_coherence": {
                # Charity is the form of all virtues
                "charity_primacy": {
                    "rule": "If charity > 0.8, other virtues should be elevated",
                    "severity": "info"
                },
                # Virtues require prudence for authenticity
                "prudence_requirement": {
                    "rule": "Moral virtues > 0.7 require prudence > 0.5",
                    "severity": "warning"
                }
            }
        }
    
    async def validate_virtue_instance(self, virtue_instance: VirtueInstance) -> Dict[str, Any]:
        """Validate individual virtue instance"""
        validation_result = {
            "is_valid": True,
            "warnings": [],
            "errors": [],
            "recommendations": []
        }
        
        # Check measurement bounds
        if not 0.0 <= virtue_instance.strength_measurement <= 1.0:
            validation_result["errors"].append("Strength measurement must be between 0.0 and 1.0")
            validation_result["is_valid"] = False
        
        # Check confidence bounds
        if not 0.0 <= virtue_instance.confidence_level <= 1.0:
            validation_result["errors"].append("Confidence level must be between 0.0 and 1.0")
            validation_result["is_valid"] = False
        
        # Validate contributing factors
        for factor, value in virtue_instance.contributing_factors.items():
            if not 0.0 <= value <= 1.0:
                validation_result["warnings"].append(f"Contributing factor '{factor}' outside normal range: {value}")
        
        # Check for virtue-specific requirements
        virtue_def = self.virtue_registry.get_virtue_definition(virtue_instance.virtue_type)
        
        # Validate integral parts are addressed
        if virtue_def.integral_parts:
            covered_parts = set(virtue_instance.contributing_factors.keys())
            required_parts = set(virtue_def.integral_parts[:2])  # Check first 2 integral parts
            missing_parts = required_parts - covered_parts
            
            if missing_parts:
                validation_result["recommendations"].append(
                    f"Consider addressing {', '.join(missing_parts)} for complete {virtue_def.english_name} assessment"
                )
        
        return validation_result
    
    async def validate_virtue_profile(
        self, 
        virtue_profile: VirtueProfile, 
        agent_history: Optional[List[VirtueProfile]] = None
    ) -> Dict[str, Any]:
        """Validate complete virtue profile for Thomistic coherence"""
        validation_result = {
            "is_valid": True,
            "warnings": [],
            "errors": [],
            "thomistic_coherence_score": 0.0,
            "improvement_suggestions": []
        }
        
        virtue_strengths = virtue_profile.virtue_strengths
        
        # Check prudence governance
        prudence_strength = virtue_strengths.get(VirtueType.PRUDENTIA, 0.0)
        cardinal_virtues = [VirtueType.IUSTITIA, VirtueType.FORTITUDO, VirtueType.TEMPERANTIA]
        strong_cardinals = [v for v in cardinal_virtues if virtue_strengths.get(v, 0.0) > 0.8]
        
        if strong_cardinals and prudence_strength < 0.6:
            validation_result["warnings"].append(
                "Strong cardinal virtues detected without adequate prudence governance"
            )
            validation_result["improvement_suggestions"].append(
                "Strengthen prudence to properly govern other cardinal virtues"
            )
        
        # Check theological virtue unity
        theological_virtues = [VirtueType.FIDES, VirtueType.SPES, VirtueType.CARITAS]
        theological_strengths = [virtue_strengths.get(v, 0.0) for v in theological_virtues]
        
        if len(theological_strengths) > 1:
            mean_theological = sum(theological_strengths) / len(theological_strengths)
            variance = sum((s - mean_theological) ** 2 for s in theological_strengths) / len(theological_strengths)
            
            if variance > 0.3:
                validation_result["warnings"].append(
                    "High variance in theological virtues - they should develop together"
                )
                validation_result["improvement_suggestions"].append(
                    "Focus on balanced development of faith, hope, and charity"
                )
        
        # Check for charity as form of virtues
        charity_strength = virtue_strengths.get(VirtueType.CARITAS, 0.0)
        if charity_strength > 0.8:
            # Other virtues should be elevated by charity
            other_virtues = [v for v in virtue_strengths.values() if v != charity_strength]
            if other_virtues and max(other_virtues) < charity_strength - 0.3:
                validation_result["recommendations"] = validation_result.get("recommendations", [])
                validation_result["recommendations"].append(
                    "High charity should elevate other virtues - consider how love informs other practices"
                )
        
        # Check for rapid changes if history available
        if agent_history and len(agent_history) > 0:
            previous_profile = agent_history[-1]
            for virtue_type, current_strength in virtue_strengths.items():
                previous_strength = previous_profile.virtue_strengths.get(virtue_type, 0.0)
                change = abs(current_strength - previous_strength)
                
                if change > 0.3:
                    validation_result["warnings"].append(
                        f"Large change in {virtue_type.value}: {change:.2f} - verify measurement accuracy"
                    )
        
        # Calculate Thomistic coherence score
        coherence_score = self._calculate_thomistic_coherence(virtue_strengths)
        validation_result["thomistic_coherence_score"] = coherence_score
        
        if coherence_score < 0.6:
            validation_result["improvement_suggestions"].append(
                "Work on better integration between virtues according to Thomistic principles"
            )
        
        return validation_result
    
    def _calculate_thomistic_coherence(self, virtue_strengths: Dict[VirtueType, float]) -> float:
        """Calculate how well virtue profile aligns with Thomistic principles"""
        coherence_factors = []
        
        # Factor 1: Prudence governance (30%)
        prudence_strength = virtue_strengths.get(VirtueType.PRUDENTIA, 0.0)
        cardinal_virtues = [VirtueType.IUSTITIA, VirtueType.FORTITUDO, VirtueType.TEMPERANTIA]
        cardinal_avg = sum(virtue_strengths.get(v, 0.0) for v in cardinal_virtues) / len(cardinal_virtues)
        
        if cardinal_avg > 0.1:  # Only penalize if there are cardinal virtues to govern
            prudence_governance = min(1.0, prudence_strength / max(0.1, cardinal_avg))
        else:
            prudence_governance = 1.0
        
        coherence_factors.append(("prudence_governance", prudence_governance, 0.3))
        
        # Factor 2: Theological virtue unity (25%)
        theological_virtues = [VirtueType.FIDES, VirtueType.SPES, VirtueType.CARITAS]
        theological_strengths = [virtue_strengths.get(v, 0.0) for v in theological_virtues]
        
        if len(theological_strengths) > 1 and max(theological_strengths) > 0.1:
            mean_theological = sum(theological_strengths) / len(theological_strengths)
            variance = sum((s - mean_theological) ** 2 for s in theological_strengths) / len(theological_strengths)
            theological_unity = 1.0 / (1.0 + variance * 5)  # Convert variance to unity score
        else:
            theological_unity = 0.8  # Neutral score if insufficient data
        
        coherence_factors.append(("theological_unity", theological_unity, 0.25))
        
        # Factor 3: Virtue integration (25%)
        # Check for reasonable relationships between connected virtues
        virtue_relationships = self.virtue_registry.virtue_hierarchy.relationships
        relationship_scores = []
        
        for rel in virtue_relationships:
            if rel.relationship_type in ["governs", "enhances"]:
                primary_strength = virtue_strengths.get(rel.primary_virtue, 0.0)
                secondary_strength = virtue_strengths.get(rel.secondary_virtue, 0.0)
                
                if primary_strength > 0.1 and secondary_strength > 0.1:
                    # Expect some positive correlation
                    relationship_score = min(1.0, secondary_strength / max(0.1, primary_strength))
                    relationship_scores.append(relationship_score)
        
        if relationship_scores:
            virtue_integration = sum(relationship_scores) / len(relationship_scores)
        else:
            virtue_integration = 0.7  # Neutral score
        
        coherence_factors.append(("virtue_integration", virtue_integration, 0.25))
        
        # Factor 4: Overall balance (20%)
        # Check that virtues are not extremely unbalanced
        all_strengths = list(virtue_strengths.values())
        if len(all_strengths) > 1:
            mean_strength = sum(all_strengths) / len(all_strengths)
            variance = sum((s - mean_strength) ** 2 for s in all_strengths) / len(all_strengths)
            balance_score = 1.0 / (1.0 + variance * 3)
        else:
            balance_score = 0.5
        
        coherence_factors.append(("virtue_balance", balance_score, 0.2))
        
        # Calculate weighted average
        total_score = sum(score * weight for _, score, weight in coherence_factors)
        
        return min(1.0, max(0.0, total_score))

class VirtueReportingService:
    """Service for generating comprehensive virtue reports and documentation"""
    
    def __init__(self, db_service: VirtueTrackingDatabaseService, analytics_service: VirtueAnalyticsService):
        self.db_service = db_service
        self.analytics_service = analytics_service
        self.logger = logging.getLogger(__name__)
    
    async def generate_comprehensive_report(
        self, 
        agent_id: str, 
        report_type: str = "comprehensive",
        time_period_days: int = 90
    ) -> Dict[str, Any]:
        """Generate comprehensive virtue development report"""
        try:
            report = {
                "report_metadata": {
                    "agent_id": agent_id,
                    "report_type": report_type,
                    "generation_timestamp": datetime.now(),
                    "time_period_days": time_period_days,
                    "report_version": "1.0"
                }
            }
            
            # Get latest virtue profile
            latest_profile = await self.db_service.get_latest_virtue_profile(agent_id)
            if not latest_profile:
                return {"error": "No virtue profile found for agent"}
            
            report["current_virtue_profile"] = self._format_virtue_profile(latest_profile)
            
            # Get development trends
            trends = await self.db_service.get_virtue_development_trends(
                agent_id=agent_id,
                time_period_days=time_period_days,
                granularity="week"
            )
            report["development_trends"] = self._format_development_trends(trends)
            
            # Get comprehensive insights
            insights = await self.analytics_service.generate_virtue_insights(agent_id, time_period_days)
            report["virtue_insights"] = insights
            
            # Generate executive summary
            report["executive_summary"] = self._generate_executive_summary(latest_profile, insights)
            
            # Generate detailed virtue analysis
            report["detailed_analysis"] = await self._generate_detailed_virtue_analysis(
                agent_id, latest_profile, time_period_days
            )
            
            # Generate recommendations
            report["recommendations"] = self._generate_comprehensive_recommendations(insights, latest_profile)
            
            # Thomistic evaluation
            report["thomistic_evaluation"] = insights.get("thomistic_comparison", {})
            
            return report
            
        except Exception as e:
            self.logger.error(f"Failed to generate comprehensive report: {e}")
            raise
    
    def _format_virtue_profile(self, profile: VirtueProfile) -> Dict[str, Any]:
        """Format virtue profile for report inclusion"""
        return {
            "assessment_timestamp": profile.assessment_timestamp.isoformat(),
            "virtue_strengths": {v.value: strength for v, strength in profile.virtue_strengths.items()},
            "dominant_virtues": [v.value for v in profile.dominant_virtues],
            "developing_virtues": [v.value for v in profile.developing_virtues],
            "virtue_integration_score": profile.virtue_integration_score,
            "moral_character_assessment": profile.moral_character_assessment,
            "virtue_interactions": profile.virtue_interactions or {}
        }
    
    def _format_development_trends(self, trends: List[Dict]) -> Dict[str, Any]:
        """Format development trends for report inclusion"""
        formatted_trends = {}
        
        # Group by virtue type
        for trend in trends:
            virtue_type = trend["virtue_type"]
            if virtue_type not in formatted_trends:
                formatted_trends[virtue_type] = []
            
            formatted_trends[virtue_type].append({
                "period": trend["period"].isoformat() if hasattr(trend["period"], "isoformat") else str(trend["period"]),
                "avg_strength": float(trend["avg_strength"]),
                "measurement_count": trend["measurement_count"],
                "variance": float(trend.get("strength_variance", 0))
            })
        
        return formatted_trends
    
    def _generate_executive_summary(self, profile: VirtueProfile, insights: Dict[str, Any]) -> str:
        """Generate executive summary of virtue development"""
        
        # Overall character level
        avg_strength = sum(profile.virtue_strengths.values()) / len(profile.virtue_strengths)
        
        if avg_strength >= 0.8:
            overall_level = "exceptional virtue development"
        elif avg_strength >= 0.6:
            overall_level = "strong virtue formation"
        elif avg_strength >= 0.4:
            overall_level = "developing moral character"
        else:
            overall_level = "early virtue formation stage"
        
        # Key strengths
        top_virtues = sorted(profile.virtue_strengths.items(), key=lambda x: x[1], reverse=True)[:2]
        strength_text = f"Primary strengths in {' and '.join([v.value.replace('_', ' ') for v, _ in top_virtues])}"
        
        # Development trajectory
        patterns = insights.get("development_patterns", {})
        improving_count = sum(1 for p in patterns.values() if p.get("direction") == "improving")
        total_tracked = len(patterns)
        
        if improving_count > total_tracked * 0.6:
            trajectory_text = "showing positive development trajectory"
        elif improving_count > total_tracked * 0.3:
            trajectory_text = "showing mixed development patterns"
        else:
            trajectory_text = "requiring focused development attention"
        
        # Integration assessment
        integration_score = profile.virtue_integration_score
        if integration_score >= 0.8:
            integration_text = "with excellent virtue integration"
        elif integration_score >= 0.6:
            integration_text = "with good virtue coordination"
        else:
            integration_text = "with opportunity for better virtue integration"
        
        summary = f"Agent demonstrates {overall_level}, {strength_text}, {trajectory_text} {integration_text}. "
        
        # Add key recommendation
        recommendations = insights.get("improvement_recommendations", [])
        if recommendations:
            priority_rec = next((r for r in recommendations if r.get("priority") == "high"), recommendations[0])
            summary += f"Primary development focus should be {priority_rec.get('description', 'continued practice')}."
        
        return summary
    
    async def _generate_detailed_virtue_analysis(
        self, 
        agent_id: str, 
        profile: VirtueProfile, 
        time_period_days: int
    ) -> Dict[str, Any]:
        """Generate detailed analysis for each virtue"""
        detailed_analysis = {}
        
        for virtue_type, current_strength in profile.virtue_strengths.items():
            # Get virtue definition
            virtue_registry = ThomisticVirtueRegistry()
            virtue_def = virtue_registry.get_virtue_definition(virtue_type)
            
            # Get recent instances
            recent_instances = await self.db_service.get_virtue_instances(
                agent_id=agent_id,
                virtue_type=virtue_type,
                start_date=datetime.now() - timedelta(days=time_period_days)
            )
            
            # Calculate statistics
            if recent_instances:
                instance_strengths = [inst.strength_measurement for inst in recent_instances]
                avg_demonstration_strength = sum(instance_strengths) / len(instance_strengths)
                consistency = 1.0 - (sum((s - avg_demonstration_strength) ** 2 for s in instance_strengths) / len(instance_strengths)) ** 0.5
                frequency = len(recent_instances) / time_period_days
            else:
                avg_demonstration_strength = 0.0
                consistency = 0.0
                frequency = 0.0
            
            detailed_analysis[virtue_type.value] = {
                "thomistic_definition": {
                    "english_name": virtue_def.english_name,
                    "latin_name": virtue_def.latin_name,
                    "definition": virtue_def.definition,
                    "source": virtue_def.thomistic_source,
                    "category": virtue_def.category.value
                },
                "current_assessment": {
                    "strength_level": current_strength,
                    "development_stage": self._classify_development_stage(current_strength),
                    "frequency_of_practice": frequency,
                    "consistency_score": consistency,
                    "avg_demonstration_quality": avg_demonstration_strength
                },
                "virtue_components": {
                    "integral_parts": virtue_def.integral_parts,
                    "subjective_parts": virtue_def.subjective_parts,
                    "potential_parts": virtue_def.potential_parts
                },
                "relationships": {
                    "connected_virtues": [v.value for v in virtue_def.connected_virtues],
                    "prerequisites": [v.value for v in virtue_def.prerequisites]
                },
                "recent_activity": {
                    "instance_count": len(recent_instances),
                    "time_period_days": time_period_days,
                    "last_demonstration": recent_instances[0].timestamp.isoformat() if recent_instances else None
                }
            }
        
        return detailed_analysis
    
    def _classify_development_stage(self, strength: float) -> str:
        """Classify virtue development stage based on strength"""
        if strength >= 0.9:
            return "Mastery"
        elif strength >= 0.8:
            return "Advanced"
        elif strength >= 0.6:
            return "Proficient"
        elif strength >= 0.4:
            return "Developing"
        elif strength >= 0.2:
            return "Beginning"
        else:
            return "Nascent"
    
    def _generate_comprehensive_recommendations(
        self, 
        insights: Dict[str, Any], 
        profile: VirtueProfile
    ) -> Dict[str, Any]:
        """Generate comprehensive recommendations for virtue development"""
        
        recommendations = {
            "immediate_priorities": [],
            "medium_term_goals": [],
            "long_term_development": [],
            "thomistic_guidance": [],
            "practical_exercises": []
        }
        
        # Extract recommendations from insights
        improvement_recs = insights.get("improvement_recommendations", [])
        
        for rec in improvement_recs:
            if rec.get("priority") == "high":
                recommendations["immediate_priorities"].append(rec)
            elif rec.get("priority") == "medium":
                recommendations["medium_term_goals"].append(rec)
            else:
                recommendations["long_term_development"].append(rec)
        
        # Add Thomistic guidance
        thomistic_comparison = insights.get("thomistic_comparison", {})
        
        for aspect, assessment in thomistic_comparison.items():
            if assessment.get("gap", 0) > 0.2:  # Significant gap from ideal
                guidance = {
                    "aspect": aspect,
                    "current_level": assessment.get("current", 0),
                    "thomistic_ideal": assessment.get("ideal", 1),
                    "guidance": self._get_thomistic_guidance(aspect, assessment)
                }
                recommendations["thomistic_guidance"].append(guidance)
        
        # Generate practical exercises
        weak_virtues = [v for v, s in profile.virtue_strengths.items() if s < 0.5]
        for virtue in weak_virtues[:3]:  # Top 3 weakest
            exercise = self._suggest_virtue_exercise(virtue)
            recommendations["practical_exercises"].append(exercise)
        
        return recommendations
    
    def _get_thomistic_guidance(self, aspect: str, assessment: Dict[str, Any]) -> str:
        """Get specific Thomistic guidance for development aspect"""
        
        guidance_map = {
            "prudence_governance": "Strengthen prudence through careful deliberation and seeking wise counsel before major decisions. Remember that prudence is the charioteer of virtues.",
            "theological_unity": "Develop faith, hope, and charity together through prayer, contemplation, and acts of love. These virtues are interconnected and should grow in harmony.",
            "cardinal_balance": "Work on balancing the cardinal virtues through integrated practice. Justice, fortitude, and temperance should support each other under prudence's guidance.",
            "virtue_integration": "Focus on how each virtue informs and strengthens the others. Virtue is not compartmentalized but forms an integrated character."
        }
        
        return guidance_map.get(aspect, "Continue developing this aspect through consistent practice and reflection.")
    
    def _suggest_virtue_exercise(self, virtue_type: VirtueType) -> Dict[str, str]:
        """Suggest practical exercise for developing specific virtue"""
        
        exercises = {
            VirtueType.PRUDENTIA: {
                "virtue": "Prudence",
                "exercise": "Daily reflection on decisions made, considering circumstances, consequences, and principles applied",
                "frequency": "Daily, 10 minutes",
                "focus": "Develop practical wisdom through deliberate analysis of choices"
            },
            VirtueType.IUSTITIA: {
                "virtue": "Justice",
                "exercise": "Regular assessment of fairness in interactions and commitment to giving each their due",
                "frequency": "Weekly review",
                "focus": "Strengthen awareness of rights, duties, and fair treatment of others"
            },
            VirtueType.FORTITUDO: {
                "virtue": "Fortitude",
                "exercise": "Gradually taking on challenging but worthwhile tasks that require perseverance",
                "frequency": "Weekly challenges",
                "focus": "Build courage in facing difficulties and persistence in good works"
            },
            VirtueType.TEMPERANTIA: {
                "virtue": "Temperance",
                "exercise": "Practice moderation in daily pleasures and desires, with specific attention to restraint",
                "frequency": "Daily practice",
                "focus": "Develop self-control and proper ordering of appetites"
            },
            VirtueType.FIDES: {
                "virtue": "Faith",
                "exercise": "Regular study and contemplation of fundamental truths and principles",
                "frequency": "Daily study, 15 minutes",
                "focus": "Strengthen assent to truth and trust in reliable authority"
            },
            VirtueType.SPES: {
                "virtue": "Hope",
                "exercise": "Daily reflection on long-term goals and confidence in achieving good outcomes",
                "frequency": "Daily reflection",
                "focus": "Maintain confident expectation and perseverance despite setbacks"
            },
            VirtueType.CARITAS: {
                "virtue": "Charity",
                "exercise": "Regular acts of genuine care for others' wellbeing and the common good",
                "frequency": "Daily acts of love",
                "focus": "Develop authentic love properly ordered toward true good"
            }
        }
        
        return exercises.get(virtue_type, {
            "virtue": virtue_type.value,
            "exercise": "Regular practice and attention to this virtue",
            "frequency": "Daily",
            "focus": "Consistent development through repeated good acts"
        })
