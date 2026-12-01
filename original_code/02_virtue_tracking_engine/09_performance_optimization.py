import asyncio
import redis
from typing import Optional, Dict, Any, List
import pickle
import hashlib
from datetime import datetime, timedelta
import logging
from dataclasses import asdict
from concurrent.futures import ThreadPoolExecutor
import multiprocessing as mp

class VirtueCalculationCache:
    """High-performance caching system for virtue calculations"""
    
    def __init__(self, redis_client: redis.Redis, default_ttl: int = 3600):
        self.redis = redis_client
        self.default_ttl = default_ttl
        self.logger = logging.getLogger(__name__)
        
        # Cache key prefixes
        self.STRENGTH_KEY_PREFIX = "virtue:strength:"
        self.PROFILE_KEY_PREFIX = "virtue:profile:"
        self.SYNERGY_KEY_PREFIX = "virtue:synergy:"
        self.INSTANCE_KEY_PREFIX = "virtue:instances:"
    
    def _generate_cache_key(self, prefix: str, *args) -> str:
        """Generate consistent cache key from arguments"""
        # Create hash of arguments for consistent key generation
        key_data = ":".join(str(arg) for arg in args)
        key_hash = hashlib.md5(key_data.encode()).hexdigest()
        return f"{prefix}{key_hash}"
    
    async def get_virtue_strength(
        self, 
        agent_id: str, 
        virtue_type: VirtueType, 
        time_window_days: int
    ) -> Optional[float]:
        """Get cached virtue strength calculation"""
        try:
            cache_key = self._generate_cache_key(
                self.STRENGTH_KEY_PREFIX, agent_id, virtue_type.value, time_window_days
            )
            
            cached_value = await self.redis.get(cache_key)
            if cached_value:
                strength_data = pickle.loads(cached_value)
                self.logger.debug(f"Cache hit for virtue strength: {cache_key}")
                return strength_data["strength"]
            
            return None
            
        except Exception as e:
            self.logger.warning(f"Cache get failed: {e}")
            return None
    
    async def set_virtue_strength(
        self, 
        agent_id: str, 
        virtue_type: VirtueType, 
        time_window_days: int,
        strength: float,
        metadata: Optional[Dict] = None
    ):
        """Cache virtue strength calculation"""
        try:
            cache_key = self._generate_cache_key(
                self.STRENGTH_KEY_PREFIX, agent_id, virtue_type.value, time_window_days
            )
            
            cache_data = {
                "strength": strength,
                "calculated_at": datetime.now(),
                "metadata": metadata or {}
            }
            
            await self.redis.setex(
                cache_key, 
                self.default_ttl, 
                pickle.dumps(cache_data)
            )
            
            self.logger.debug(f"Cached virtue strength: {cache_key}")
            
        except Exception as e:
            self.logger.warning(f"Cache set failed: {e}")
    
    async def get_virtue_profile(self, agent_id: str) -> Optional[VirtueProfile]:
        """Get cached virtue profile"""
        try:
            cache_key = self._generate_cache_key(self.PROFILE_KEY_PREFIX, agent_id)
            
            cached_value = await self.redis.get(cache_key)
            if cached_value:
                profile_data = pickle.loads(cached_value)
                self.logger.debug(f"Cache hit for virtue profile: {cache_key}")
                
                # Reconstruct VirtueProfile object
                virtue_strengths = {VirtueType(k): v for k, v in profile_data["virtue_strengths"].items()}
                virtue_development_rates = None
                if profile_data.get("virtue_development_rates"):
                    virtue_development_rates = {VirtueType(k): v for k, v in profile_data["virtue_development_rates"].items()}
                
                return VirtueProfile(
                    agent_id=profile_data["agent_id"],
                    assessment_timestamp=profile_data["assessment_timestamp"],
                    virtue_strengths=virtue_strengths,
                    virtue_development_rates=virtue_development_rates,
                    virtue_interactions=profile_data.get("virtue_interactions"),
                    dominant_virtues=[VirtueType(v) for v in profile_data["dominant_virtues"]],
                    developing_virtues=[VirtueType(v) for v in profile_data["developing_virtues"]],
                    virtue_integration_score=profile_data["virtue_integration_score"],
                    moral_character_assessment=profile_data["moral_character_assessment"]
                )
            
            return None
            
        except Exception as e:
            self.logger.warning(f"Cache get profile failed: {e}")
            return None
    
    async def set_virtue_profile(self, profile: VirtueProfile, ttl: Optional[int] = None):
        """Cache virtue profile"""
        try:
            cache_key = self._generate_cache_key(self.PROFILE_KEY_PREFIX, profile.agent_id)
            
            # Serialize profile data
            cache_data = {
                "agent_id": profile.agent_id,
                "assessment_timestamp": profile.assessment_timestamp,
                "virtue_strengths": {k.value: v for k, v in profile.virtue_strengths.items()},
                "virtue_development_rates": {k.value: v for k, v in profile.virtue_development_rates.items()} if profile.virtue_development_rates else None,
                "virtue_interactions": profile.virtue_interactions,
                "dominant_virtues": [v.value for v in profile.dominant_virtues],
                "developing_virtues": [v.value for v in profile.developing_virtues],
                "virtue_integration_score": profile.virtue_integration_score,
                "moral_character_assessment": profile.moral_character_assessment,
                "cached_at": datetime.now()
            }
            
            await self.redis.setex(
                cache_key,
                ttl or self.default_ttl,
                pickle.dumps(cache_data)
            )
            
            self.logger.debug(f"Cached virtue profile: {cache_key}")
            
        except Exception as e:
            self.logger.warning(f"Cache set profile failed: {e}")
    
    async def invalidate_agent_cache(self, agent_id: str):
        """Invalidate all cached data for an agent"""
        try:
            # Find and delete all keys related to this agent
            patterns = [
                f"{self.STRENGTH_KEY_PREFIX}*{agent_id}*",
                f"{self.PROFILE_KEY_PREFIX}*{agent_id}*",
                f"{self.SYNERGY_KEY_PREFIX}*{agent_id}*",
                f"{self.INSTANCE_KEY_PREFIX}*{agent_id}*"
            ]
            
            for pattern in patterns:
                async for key in self.redis.scan_iter(match=pattern):
                    await self.redis.delete(key)
            
            self.logger.info(f"Invalidated cache for agent: {agent_id}")
            
        except Exception as e:
            self.logger.warning(f"Cache invalidation failed: {e}")

class OptimizedVirtueStrengthCalculator(VirtueStrengthCalculator):
    """Performance-optimized version of virtue strength calculator"""
    
    def __init__(self, virtue_registry: ThomisticVirtueRegistry, cache: VirtueCalculationCache):
        super().__init__(virtue_registry)
        self.cache = cache
        self.executor = ThreadPoolExecutor(max_workers=mp.cpu_count())
        self.batch_size = 100  # Process demonstrations in batches
    
    async def measure_virtue_strength_cached(
        self,
        virtue_type: VirtueType,
        agent_id: str,
        time_window_days: int = 30,
        force_recalculation: bool = False
    ) -> float:
        """Measure virtue strength with caching"""
        
        # Check cache first (unless forced recalculation)
        if not force_recalculation:
            cached_strength = await self.cache.get_virtue_strength(
                agent_id, virtue_type, time_window_days
            )
            if cached_strength is not None:
                return cached_strength
        
        # Get recent demonstrations (this would normally hit database)
        recent_demonstrations = await self._get_recent_demonstrations(
            agent_id, virtue_type, time_window_days
        )
        
        # Calculate strength
        calculated_strength = await self._calculate_strength_optimized(
            virtue_type, recent_demonstrations, time_window_days
        )
        
        # Cache result
        await self.cache.set_virtue_strength(
            agent_id, virtue_type, time_window_days, calculated_strength,
            metadata={"demonstration_count": len(recent_demonstrations)}
        )
        
        return calculated_strength
    
    async def _calculate_strength_optimized(
        self,
        virtue_type: VirtueType,
        demonstrations: List[VirtueInstance],
        time_window_days: int
    ) -> float:
        """Optimized strength calculation using async processing"""
        
        if not demonstrations:
            return 0.0
        
        # Process demonstrations in batches for better performance
        if len(demonstrations) > self.batch_size:
            return await self._calculate_strength_batched(
                virtue_type, demonstrations, time_window_days
            )
        else:
            return await self._calculate_strength_single_batch(
                virtue_type, demonstrations, time_window_days
            )
    
    async def _calculate_strength_batched(
        self,
        virtue_type: VirtueType,
        demonstrations: List[VirtueInstance],
        time_window_days: int
    ) -> float:
        """Calculate strength for large datasets using batching"""
        
        # Split demonstrations into batches
        batches = [
            demonstrations[i:i + self.batch_size] 
            for i in range(0, len(demonstrations), self.batch_size)
        ]
        
        # Process batches concurrently
        loop = asyncio.get_event_loop()
        
        batch_results = await asyncio.gather(*[
            loop.run_in_executor(
                self.executor,
                self._process_demonstration_batch,
                virtue_type,
                batch
            )
            for batch in batches
        ])
        
        # Combine batch results
        total_quality = sum(result["total_quality"] for result in batch_results)
        total_count = sum(result["count"] for result in batch_results)
        combined_factors = self._combine_batch_factors(batch_results)
        
        if total_count == 0:
            return 0.0
        
        # Calculate final strength
        base_strength = total_quality / total_count
        habit_multiplier = self.habit_strength_model.calculate_habit_strength(
            repetition_count=total_count,
            time_distribution=combined_factors["time_distribution"],
            consistency_score=combined_factors["consistency"]
        )
        
        difficulty_adjustment = combined_factors["difficulty_adjustment"]
        virtue_specific_adjustment = combined_factors["virtue_specific"]
        
        final_strength = min(1.0, base_strength * habit_multiplier * 
                           difficulty_adjustment * virtue_specific_adjustment)
        
        return final_strength
    
    def _process_demonstration_batch(
        self,
        virtue_type: VirtueType,
        batch: List[VirtueInstance]
    ) -> Dict[str, Any]:
        """Process a batch of demonstrations (CPU-intensive work)"""
        
        quality_scores = [demo.strength_measurement for demo in batch]
        total_quality = sum(quality_scores)
        
        # Calculate batch-specific factors
        time_distribution = self._analyze_time_distribution(batch)
        consistency = self._calculate_consistency(quality_scores)
        difficulty_adjustment = self._calculate_difficulty_adjustment(batch)
        virtue_specific = self._apply_virtue_specific_logic(virtue_type, batch)
        
        return {
            "total_quality": total_quality,
            "count": len(batch),
            "time_distribution": time_distribution,
            "consistency": consistency,
            "difficulty_adjustment": difficulty_adjustment,
            "virtue_specific": virtue_specific
        }
    
    def _combine_batch_factors(self, batch_results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Combine factors from multiple batches"""
        
        total_count = sum(result["count"] for result in batch_results)
        
        if total_count == 0:
            return {
                "time_distribution": {"regularity_score": 0.5, "recent_frequency": 0.5},
                "consistency": 0.5,
                "difficulty_adjustment": 1.0,
                "virtue_specific": 1.0
            }
        
        # Weighted average based on batch sizes
        combined_consistency = sum(
            result["consistency"] * result["count"] for result in batch_results
        ) / total_count
        
        combined_difficulty = sum(
            result["difficulty_adjustment"] * result["count"] for result in batch_results
        ) / total_count
        
        combined_virtue_specific = sum(
            result["virtue_specific"] * result["count"] for result in batch_results
        ) / total_count
        
        # Combine time distributions
        total_regularity = sum(
            result["time_distribution"]["regularity_score"] * result["count"] 
            for result in batch_results
        ) / total_count
        
        total_frequency = sum(
            result["time_distribution"]["recent_frequency"] * result["count"] 
            for result in batch_results
        ) / total_count
        
        return {
            "time_distribution": {
                "regularity_score": total_regularity,
                "recent_frequency": total_frequency
            },
            "consistency": combined_consistency,
            "difficulty_adjustment": combined_difficulty,
            "virtue_specific": combined_virtue_specific
        }
    
    async def _get_recent_demonstrations(
        self,
        agent_id: str,
        virtue_type: VirtueType,
        time_window_days: int
    ) -> List[VirtueInstance]:
        """Get recent demonstrations (would interface with database service)"""
        # This would be implemented to interface with the database service
        # Placeholder implementation
        return []

class VirtueCalculationOptimizer:
    """Optimizer for virtue calculation performance"""
    
    def __init__(self):
        self.calculation_metrics = {}
        self.performance_thresholds = {
            "strength_calculation_ms": 100,
            "profile_generation_ms": 500,
            "synergy_calculation_ms": 50
        }
        self.logger = logging.getLogger(__name__)
    
    def measure_calculation_performance(self, operation_name: str):
        """Decorator to measure calculation performance"""
        def decorator(func):
            async def wrapper(*args, **kwargs):
                start_time = asyncio.get_event_loop().time()
                
                try:
                    result = await func(*args, **kwargs)
                    
                    end_time = asyncio.get_event_loop().time()
                    duration_ms = (end_time - start_time) * 1000
                    
                    # Record metrics
                    self._record_performance_metric(operation_name, duration_ms, True)
                    
                    # Check if performance is degrading
                    if duration_ms > self.performance_thresholds.get(operation_name, 1000):
                        self.logger.warning(
                            f"Performance degradation detected: {operation_name} took {duration_ms:.2f}ms"
                        )
                    
                    return result
                    
                except Exception as e:
                    end_time = asyncio.get_event_loop().time()
                    duration_ms = (end_time - start_time) * 1000
                    
                    # Record failed operation
                    self._record_performance_metric(operation_name, duration_ms, False)
                    raise
            
            return wrapper
        return decorator
    
    def _record_performance_metric(self, operation_name: str, duration_ms: float, success: bool):
        """Record performance metric"""
        if operation_name not in self.calculation_metrics:
            self.calculation_metrics[operation_name] = {
                "total_operations": 0,
                "successful_operations": 0,
                "total_duration_ms": 0.0,
                "min_duration_ms": float('inf'),
                "max_duration_ms": 0.0,
                "recent_durations": []
            }
        
        metrics = self.calculation_metrics[operation_name]
        metrics["total_operations"] += 1
        if success:
            metrics["successful_operations"] += 1
        
        metrics["total_duration_ms"] += duration_ms
        metrics["min_duration_ms"] = min(metrics["min_duration_ms"], duration_ms)
        metrics["max_duration_ms"] = max(metrics["max_duration_ms"], duration_ms)
        
        # Keep recent durations for moving average (last 100 operations)
        metrics["recent_durations"].append(duration_ms)
        if len(metrics["recent_durations"]) > 100:
            metrics["recent_durations"].pop(0)
    
    def get_performance_summary(self) -> Dict[str, Any]:
        """Get performance summary for all operations"""
        summary = {}
        
        for operation_name, metrics in self.calculation_metrics.items():
            if metrics["total_operations"] > 0:
                avg_duration = metrics["total_duration_ms"] / metrics["total_operations"]
                success_rate = metrics["successful_operations"] / metrics["total_operations"]
                
                recent_avg = (
                    sum(metrics["recent_durations"]) / len(metrics["recent_durations"])
                    if metrics["recent_durations"] else 0
                )
                
                summary[operation_name] = {
                    "total_operations": metrics["total_operations"],
                    "success_rate": success_rate,
                    "avg_duration_ms": avg_duration,
                    "recent_avg_duration_ms": recent_avg,
                    "min_duration_ms": metrics["min_duration_ms"],
                    "max_duration_ms": metrics["max_duration_ms"],
                    "performance_status": "good" if recent_avg < self.performance_thresholds.get(operation_name, 1000) else "degraded"
                }
        
        return summary

class DatabaseOptimizationService:
    """Service for optimizing database operations"""
    
    def __init__(self, connection_pool):
        self.pool = connection_pool
        self.query_cache = {}
        self.logger = logging.getLogger(__name__)
    
    async def execute_optimized_query(
        self,
        query: str,
        params: tuple,
        cache_key: Optional[str] = None,
        cache_ttl: int = 300
    ) -> List[Dict]:
        """Execute database query with optimization"""
        
        # Check query cache if cache_key provided
        if cache_key and cache_key in self.query_cache:
            cache_entry = self.query_cache[cache_key]
            if datetime.now() - cache_entry["timestamp"] < timedelta(seconds=cache_ttl):
                self.logger.debug(f"Query cache hit: {cache_key}")
                return cache_entry["results"]
        
        # Execute query with connection pooling
        async with self.pool.acquire() as conn:
            try:
                # Use prepared statement for better performance
                stmt = await conn.prepare(query)
                results = await stmt.fetch(*params)
                
                # Convert to list of dicts
                result_list = [dict(row) for row in results]
                
                # Cache results if cache_key provided
                if cache_key:
                    self.query_cache[cache_key] = {
                        "results": result_list,
                        "timestamp": datetime.now()
                    }
                
                return result_list
                
            except Exception as e:
                self.logger.error(f"Database query failed: {e}")
                raise
    
    async def batch_insert_virtue_instances(
        self,
        virtue_instances: List[VirtueInstance],
        agent_id: str
    ):
        """Optimized batch insert for virtue instances"""
        
        if not virtue_instances:
            return
        
        async with self.pool.acquire() as conn:
            try:
                # Prepare batch insert query
                query = """
                INSERT INTO virtue_instances (
                    id, agent_id, virtue_type, demonstration_context, 
                    strength_measurement, confidence_level, timestamp,
                    contributing_factors, circumstantial_modifiers, validation_sources
                ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10)
                """
                
                # Prepare data for batch insert
                batch_data = []
                for instance in virtue_instances:
                    batch_data.append((
                        instance.id,
                        agent_id,
                        instance.virtue_type.value,
                        instance.demonstration_context,
                        instance.strength_measurement,
                        instance.confidence_level,
                        instance.timestamp,
                        json.dumps(instance.contributing_factors),
                        json.dumps(instance.circumstantial_modifiers),
                        instance.validation_sources
                    ))
                
                # Execute batch insert
                await conn.executemany(query, batch_data)
                
                self.logger.info(f"Batch inserted {len(virtue_instances)} virtue instances")
                
            except Exception as e:
                self.logger.error(f"Batch insert failed: {e}")
                raise
    
    async def get_aggregated_virtue_metrics(
        self,
        agent_id: str,
        time_window_days: int
    ) -> Dict[str, Any]:
        """Get aggregated virtue metrics with optimized query"""
        
        cache_key = f"metrics:{agent_id}:{time_window_days}"
        
        query = """
        SELECT 
            virtue_type,
            COUNT(*) as instance_count,
            AVG(strength_measurement) as avg_strength,
            STDDEV(strength_measurement) as strength_stddev,
            MIN(strength_measurement) as min_strength,
            MAX(strength_measurement) as max_strength,
            AVG(confidence_level) as avg_confidence
        FROM virtue_instances 
        WHERE agent_id = $1 
        AND timestamp >= $2
        GROUP BY virtue_type
        """
        
        start_date = datetime.now() - timedelta(days=time_window_days)
        results = await self.execute_optimized_query(
            query, (agent_id, start_date), cache_key, cache_ttl=600
        )
        
        # Convert to more useful format
        metrics = {}
        for row in results:
            metrics[row["virtue_type"]] = {
                "instance_count": row["instance_count"],
                "avg_strength": float(row["avg_strength"]),
                "strength_stddev": float(row["strength_stddev"] or 0),
                "min_strength": float(row["min_strength"]),
                "max_strength": float(row["max_strength"]),
                "avg_confidence": float(row["avg_confidence"])
            }
        
        return metrics
    
    async def cleanup_old_data(self, retention_days: int = 365):
        """Clean up old data to maintain database performance"""
        
        cutoff_date = datetime.now() - timedelta(days=retention_days)
        
        async with self.pool.acquire() as conn:
            try:
                # Clean up old virtue instances
                deleted_instances = await conn.execute(
                    "DELETE FROM virtue_instances WHERE timestamp < $1",
                    cutoff_date
                )
                
                # Clean up old strength calculations
                deleted_calculations = await conn.execute(
                    "DELETE FROM virtue_strength_calculations WHERE calculation_timestamp < $1",
                    cutoff_date
                )
                
                # Clean up old profiles (keep at least one per agent)
                await conn.execute("""
                    DELETE FROM virtue_profiles 
                    WHERE assessment_timestamp < $1 
                    AND id NOT IN (
                        SELECT DISTINCT ON (agent_id) id 
                        FROM virtue_profiles 
                        ORDER BY agent_id, assessment_timestamp DESC
                    )
                """, cutoff_date)
                
                self.logger.info(
                    f"Cleanup completed: {deleted_instances} instances, "
                    f"{deleted_calculations} calculations removed"
                )
                
            except Exception as e:
                self.logger.error(f"Data cleanup failed: {e}")
                raise

class VirtueCalculationPool:
    """Pool for managing concurrent virtue calculations"""
    
    def __init__(self, max_workers: int = None, queue_size: int = 1000):
        self.max_workers = max_workers or mp.cpu_count() * 2
        self.executor = ThreadPoolExecutor(max_workers=self.max_workers)
        self.calculation_queue = asyncio.Queue(maxsize=queue_size)
        self.active_calculations = {}
        self.logger = logging.getLogger(__name__)
        self.performance_metrics = VirtueCalculationOptimizer()
    
    async def submit_calculation(
        self,
        calculation_id: str,
        calculation_func: callable,
        *args,
        **kwargs
    ) -> asyncio.Future:
        """Submit calculation to the pool"""
        
        if calculation_id in self.active_calculations:
            # Return existing calculation if already running
            return self.active_calculations[calculation_id]
        
        # Create future for this calculation
        future = asyncio.get_event_loop().create_future()
        self.active_calculations[calculation_id] = future
        
        # Add to queue
        await self.calculation_queue.put({
            "id": calculation_id,
            "func": calculation_func,
            "args": args,
            "kwargs": kwargs,
            "future": future
        })
        
        return future
    
    async def start_workers(self):
        """Start worker tasks to process calculations"""
        workers = []
        for i in range(self.max_workers):
            worker = asyncio.create_task(self._worker(f"worker-{i}"))
            workers.append(worker)
        
        self.logger.info(f"Started {self.max_workers} calculation workers")
        return workers
    
    async def _worker(self, worker_name: str):
        """Worker task to process calculation queue"""
        while True:
            try:
                # Get calculation from queue
                calculation = await self.calculation_queue.get()
                calculation_id = calculation["id"]
                
                self.logger.debug(f"{worker_name} processing {calculation_id}")
                
                try:
                    # Execute calculation in thread pool
                    loop = asyncio.get_event_loop()
                    result = await loop.run_in_executor(
                        self.executor,
                        calculation["func"],
                        *calculation["args"],
                        **calculation["kwargs"]
                    )
                    
                    # Set result on future
                    calculation["future"].set_result(result)
                    
                except Exception as e:
                    # Set exception on future
                    calculation["future"].set_exception(e)
                    self.logger.error(f"Calculation {calculation_id} failed: {e}")
                
                finally:
                    # Remove from active calculations
                    self.active_calculations.pop(calculation_id, None)
                    self.calculation_queue.task_done()
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Worker {worker_name} error: {e}")
                await asyncio.sleep(1)  # Brief pause before continuing
    
    async def get_calculation_status(self) -> Dict[str, Any]:
        """Get status of calculation pool"""
        return {
            "max_workers": self.max_workers,
            "active_calculations": len(self.active_calculations),
            "queue_size": self.calculation_queue.qsize(),
            "queue_max_size": self.calculation_queue.maxsize,
            "performance_metrics": self.performance_metrics.get_performance_summary()
        }
    
    async def shutdown(self):
        """Shutdown calculation pool"""
        # Cancel all active calculations
        for future in self.active_calculations.values():
            future.cancel()
        
        # Shutdown thread pool
        self.executor.shutdown(wait=True)
        
        self.logger.info("Calculation pool shutdown complete")

class VirtueMemoryOptimizer:
    """Optimizer for memory usage in virtue calculations"""
    
    def __init__(self):
        self.memory_threshold_mb = 500  # Alert if memory usage exceeds this
        self.gc_frequency = 1000  # Run garbage collection every N operations
        self.operation_count = 0
        self.logger = logging.getLogger(__name__)
    
    def monitor_memory_usage(self):
        """Monitor current memory usage"""
        try:
            import psutil
            process = psutil.Process()
            memory_mb = process.memory_info().rss / 1024 / 1024
            
            if memory_mb > self.memory_threshold_mb:
                self.logger.warning(f"High memory usage detected: {memory_mb:.2f} MB")
                
                # Force garbage collection
                import gc
                gc.collect()
                
                # Log post-GC memory
                post_gc_memory = process.memory_info().rss / 1024 / 1024
                self.logger.info(f"Post-GC memory: {post_gc_memory:.2f} MB")
            
            return memory_mb
            
        except ImportError:
            # psutil not available
            return 0
    
    def optimize_virtue_instance_storage(
        self, 
        instances: List[VirtueInstance]
    ) -> List[Dict[str, Any]]:
        """Optimize storage of virtue instances to reduce memory usage"""
        
        optimized_instances = []
        
        for instance in instances:
            # Store only essential data, compress where possible
            optimized = {
                "id": instance.id,
                "vt": instance.virtue_type.value[:4],  # Abbreviated virtue type
                "sm": round(instance.strength_measurement, 3),  # Round to 3 decimals
                "cl": round(instance.confidence_level, 3),
                "ts": int(instance.timestamp.timestamp()),  # Unix timestamp
                "cf": {k[:3]: round(v, 2) for k, v in instance.contributing_factors.items()},  # Abbreviated keys
                "cm": {k[:3]: round(v, 2) for k, v in instance.circumstantial_modifiers.items()}
            }
            optimized_instances.append(optimized)
        
        self.operation_count += 1
        
        # Periodic garbage collection
        if self.operation_count % self.gc_frequency == 0:
            import gc
            gc.collect()
            self.logger.debug(f"Performed garbage collection after {self.operation_count} operations")
        
        return optimized_instances
    
    def create_memory_efficient_profile(
        self, 
        virtue_strengths: Dict[VirtueType, float]
    ) -> Dict[str, Any]:
        """Create memory-efficient virtue profile representation"""
        
        # Use abbreviated virtue names and rounded values
        efficient_profile = {}
        
        virtue_abbreviations = {
            VirtueType.PRUDENTIA: "PRU",
            VirtueType.IUSTITIA: "JUS",
            VirtueType.FORTITUDO: "FOR",
            VirtueType.TEMPERANTIA: "TEM",
            VirtueType.FIDES: "FAI",
            VirtueType.SPES: "HOP",
            VirtueType.CARITAS: "CHA",
            VirtueType.SAPIENTIA: "WIS",
            VirtueType.INTELLECTUS: "INT",
            VirtueType.SCIENTIA: "SCI",
            VirtueType.ARS: "ART"
        }
        
        for virtue, strength in virtue_strengths.items():
            abbrev = virtue_abbreviations.get(virtue, virtue.value[:3].upper())
            efficient_profile[abbrev] = round(strength, 3)
        
        return efficient_profile

# Performance monitoring and alerting
class VirtuePerformanceMonitor:
    """Monitor performance of virtue tracking system"""
    
    def __init__(self, alert_threshold_ms: int = 1000):
        self.alert_threshold_ms = alert_threshold_ms
        self.performance_history = {}
        self.alerts = []
        self.logger = logging.getLogger(__name__)
    
    async def start_monitoring(self, interval_seconds: int = 60):
        """Start background performance monitoring"""
        while True:
            try:
                await self._collect_performance_metrics()
                await asyncio.sleep(interval_seconds)
            except Exception as e:
                self.logger.error(f"Performance monitoring error: {e}")
                await asyncio.sleep(interval_seconds)
    
    async def _collect_performance_metrics(self):
        """Collect system performance metrics"""
        timestamp = datetime.now()
        
        try:
            import psutil
            
            # System metrics
            cpu_percent = psutil.cpu_percent()
            memory_percent = psutil.virtual_memory().percent
            disk_usage = psutil.disk_usage('/').percent
            
            # Application metrics (would be collected from various services)
            app_metrics = {
                "cpu_percent": cpu_percent,
                "memory_percent": memory_percent,
                "disk_usage_percent": disk_usage,
                "timestamp": timestamp
            }
            
            # Store metrics
            self.performance_history[timestamp] = app_metrics
            
            # Check for performance issues
            await self._check_performance_alerts(app_metrics)
            
            # Cleanup old metrics (keep last 24 hours)
            cutoff_time = timestamp - timedelta(hours=24)
            self.performance_history = {
                ts: metrics for ts, metrics in self.performance_history.items()
                if ts > cutoff_time
            }
            
        except ImportError:
            self.logger.warning("psutil not available for performance monitoring")
    
    async def _check_performance_alerts(self, metrics: Dict[str, Any]):
        """Check for performance alerts"""
        
        alerts = []
        
        if metrics["cpu_percent"] > 80:
            alerts.append({
                "type": "high_cpu",
                "value": metrics["cpu_percent"],
                "threshold": 80,
                "timestamp": metrics["timestamp"]
            })
        
        if metrics["memory_percent"] > 85:
            alerts.append({
                "type": "high_memory",
                "value": metrics["memory_percent"],
                "threshold": 85,
                "timestamp": metrics["timestamp"]
            })
        
        if metrics["disk_usage_percent"] > 90:
            alerts.append({
                "type": "high_disk_usage",
                "value": metrics["disk_usage_percent"],
                "threshold": 90,
                "timestamp": metrics["timestamp"]
            })
        
        for alert in alerts:
            self.logger.warning(f"Performance alert: {alert}")
            self.alerts.append(alert)
        
        # Keep only recent alerts (last 24 hours)
        cutoff_time = metrics["timestamp"] - timedelta(hours=24)
        self.alerts = [
            alert for alert in self.alerts 
            if alert["timestamp"] > cutoff_time
        ]
    
    def get_performance_report(self) -> Dict[str, Any]:
        """Get performance report"""
        
        if not self.performance_history:
            return {"error": "No performance data available"}
        
        recent_metrics = list(self.performance_history.values())[-10:]  # Last 10 measurements
        
        avg_cpu = sum(m["cpu_percent"] for m in recent_metrics) / len(recent_metrics)
        avg_memory = sum(m["memory_percent"] for m in recent_metrics) / len(recent_metrics)
        avg_disk = sum(m["disk_usage_percent"] for m in recent_metrics) / len(recent_metrics)
        
        return {
            "current_performance": {
                "avg_cpu_percent": round(avg_cpu, 2),
                "avg_memory_percent": round(avg_memory, 2),
                "avg_disk_usage_percent": round(avg_disk, 2)
            },
            "recent_alerts": self.alerts[-5:],  # Last 5 alerts
            "total_measurements": len(self.performance_history),
            "monitoring_period_hours": 24
        }
