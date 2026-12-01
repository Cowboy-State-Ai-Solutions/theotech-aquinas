from abc import ABC, abstractmethod
from typing import Protocol, runtime_checkable, Any, Optional
import asyncio
from dataclasses import dataclass
from enum import Enum
import json
from datetime import datetime

class IntegrationPattern(Enum):
    """Integration patterns for virtue tracking system"""
    EVENT_DRIVEN = "event_driven"
    REST_API = "rest_api"
    MESSAGE_QUEUE = "message_queue"
    WEBHOOK = "webhook"
    BATCH_PROCESSING = "batch_processing"
    REAL_TIME_STREAMING = "real_time_streaming"

@runtime_checkable
class VirtueIntegrationProtocol(Protocol):
    """Protocol for virtue tracking integrations"""
    
    async def initialize_integration(self, config: Dict[str, Any]) -> bool:
        """Initialize the integration with given configuration"""
        ...
    
    async def send_virtue_data(self, data: Dict[str, Any]) -> bool:
        """Send virtue data to external system"""
        ...
    
    async def receive_virtue_data(self) -> Optional[Dict[str, Any]]:
        """Receive virtue data from external system"""
        ...
    
    async def health_check(self) -> Dict[str, Any]:
        """Check health status of integration"""
        ...

@dataclass
class IntegrationEvent:
    """Event for virtue tracking integrations"""
    event_id: str
    event_type: str
    source_system: str
    target_system: str
    data: Dict[str, Any]
    timestamp: datetime
    metadata: Optional[Dict[str, Any]] = None

class VirtueIntegrationManager:
    """Manager for all virtue tracking integrations"""
    
    def __init__(self):
        self.integrations = {}
        self.event_handlers = {}
        self.message_queue = asyncio.Queue()
        self.logger = logging.getLogger(__name__)
        self.running = False
    
    async def register_integration(
        self, 
        integration_name: str, 
        integration: VirtueIntegrationProtocol,
        config: Dict[str, Any]
    ):
        """Register a new integration"""
        try:
            # Initialize the integration
            success = await integration.initialize_integration(config)
            if success:
                self.integrations[integration_name] = {
                    "integration": integration,
                    "config": config,
                    "status": "active",
                    "last_health_check": None
                }
                self.logger.info(f"Registered integration: {integration_name}")
            else:
                raise Exception(f"Failed to initialize integration: {integration_name}")
                
        except Exception as e:
            self.logger.error(f"Failed to register integration {integration_name}: {e}")
            raise
    
    async def start_integration_processing(self):
        """Start processing integration events"""
        self.running = True
        
        # Start event processing task
        event_processor = asyncio.create_task(self._process_integration_events())
        
        # Start health check task
        health_checker = asyncio.create_task(self._periodic_health_checks())
        
        self.logger.info("Started integration processing")
        
        try:
            await asyncio.gather(event_processor, health_checker)
        except asyncio.CancelledError:
            self.running = False
            self.logger.info("Integration processing stopped")
    
    async def send_virtue_event(
        self, 
        target_integration: str, 
        event_data: Dict[str, Any]
    ):
        """Send virtue event to specific integration"""
        if target_integration not in self.integrations:
            raise ValueError(f"Integration not found: {target_integration}")
        
        integration_info = self.integrations[target_integration]
        if integration_info["status"] != "active":
            raise Exception(f"Integration not active: {target_integration}")
        
        try:
            integration = integration_info["integration"]
            success = await integration.send_virtue_data(event_data)
            
            if not success:
                self.logger.error(f"Failed to send data to {target_integration}")
            
            return success
            
        except Exception as e:
            self.logger.error(f"Error sending to {target_integration}: {e}")
            # Mark integration as failed
            integration_info["status"] = "failed"
            raise
    
    async def broadcast_virtue_event(self, event_data: Dict[str, Any]):
        """Broadcast virtue event to all active integrations"""
        results = {}
        
        for integration_name, integration_info in self.integrations.items():
            if integration_info["status"] == "active":
                try:
                    success = await self.send_virtue_event(integration_name, event_data)
                    results[integration_name] = "success" if success else "failed"
                except Exception as e:
                    results[integration_name] = f"error: {str(e)}"
        
        return results
    
    async def _process_integration_events(self):
        """Process events from integration queue"""
        while self.running:
            try:
                # Wait for event with timeout
                event = await asyncio.wait_for(self.message_queue.get(), timeout=1.0)
                
                # Process the event
                await self._handle_integration_event(event)
                
                self.message_queue.task_done()
                
            except asyncio.TimeoutError:
                continue
            except Exception as e:
                self.logger.error(f"Error processing integration event: {e}")
    
    async def _handle_integration_event(self, event: IntegrationEvent):
        """Handle individual integration event"""
        try:
            # Route event to appropriate integration
            if event.target_system in self.integrations:
                await self.send_virtue_event(event.target_system, event.data)
            elif event.target_system == "broadcast":
                await self.broadcast_virtue_event(event.data)
            else:
                self.logger.warning(f"Unknown target system: {event.target_system}")
                
        except Exception as e:
            self.logger.error(f"Failed to handle event {event.event_id}: {e}")
    
    async def _periodic_health_checks(self):
        """Perform periodic health checks on integrations"""
        while self.running:
            try:
                for integration_name, integration_info in self.integrations.items():
                    try:
                        integration = integration_info["integration"]
                        health_status = await integration.health_check()
                        
                        integration_info["last_health_check"] = datetime.now()
                        
                        if health_status.get("status") == "healthy":
                            if integration_info["status"] == "failed":
                                integration_info["status"] = "active"
                                self.logger.info(f"Integration {integration_name} recovered")
                        else:
                            integration_info["status"] = "failed"
                            self.logger.warning(f"Integration {integration_name} unhealthy: {health_status}")
                            
                    except Exception as e:
                        integration_info["status"] = "failed"
                        self.logger.error(f"Health check failed for {integration_name}: {e}")
                
                # Wait before next health check cycle
                await asyncio.sleep(60)  # Check every minute
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Health check cycle error: {e}")
                await asyncio.sleep(60)
    
    def get_integration_status(self) -> Dict[str, Any]:
        """Get status of all integrations"""
        status = {}
        
        for integration_name, integration_info in self.integrations.items():
            status[integration_name] = {
                "status": integration_info["status"],
                "last_health_check": integration_info["last_health_check"],
                "config": {k: v for k, v in integration_info["config"].items() if k != "credentials"}
            }
        
        return status

class AISystemIntegration(VirtueIntegrationProtocol):
    """Integration with external AI systems"""
    
    def __init__(self):
        self.config = {}
        self.session = None
        self.logger = logging.getLogger(__name__)
        self.api_endpoint = None
        self.api_key = None
    
    async def initialize_integration(self, config: Dict[str, Any]) -> bool:
        """Initialize AI system integration"""
        try:
            self.config = config
            self.api_endpoint = config.get("api_endpoint")
            self.api_key = config.get("api_key")
            
            if not self.api_endpoint or not self.api_key:
                raise ValueError("Missing required configuration: api_endpoint, api_key")
            
            # Initialize HTTP session
            import aiohttp
            self.session = aiohttp.ClientSession(
                headers={"Authorization": f"Bearer {self.api_key}"},
                timeout=aiohttp.ClientTimeout(total=30)
            )
            
            # Test connection
            health_status = await self.health_check()
            return health_status.get("status") == "healthy"
            
        except Exception as e:
            self.logger.error(f"Failed to initialize AI system integration: {e}")
            return False
    
    async def send_virtue_data(self, data: Dict[str, Any]) -> bool:
        """Send virtue data to AI system"""
        try:
            if not self.session:
                return False
            
            # Format data for AI system
            formatted_data = self._format_virtue_data_for_ai(data)
            
            async with self.session.post(
                f"{self.api_endpoint}/virtue-data",
                json=formatted_data
            ) as response:
                if response.status == 200:
                    self.logger.debug("Virtue data sent to AI system successfully")
                    return True
                else:
                    self.logger.error(f"AI system returned status {response.status}")
                    return False
                    
        except Exception as e:
            self.logger.error(f"Failed to send virtue data to AI system: {e}")
            return False
    
    async def receive_virtue_data(self) -> Optional[Dict[str, Any]]:
        """Receive virtue data from AI system"""
        try:
            if not self.session:
                return None
            
            async with self.session.get(
                f"{self.api_endpoint}/virtue-feedback"
            ) as response:
                if response.status == 200:
                    data = await response.json()
                    return self._parse_ai_virtue_data(data)
                elif response.status == 204:
                    # No data available
                    return None
                else:
                    self.logger.error(f"AI system returned status {response.status}")
                    return None
                    
        except Exception as e:
            self.logger.error(f"Failed to receive virtue data from AI system: {e}")
            return None
    
    async def health_check(self) -> Dict[str, Any]:
        """Check health of AI system integration"""
        try:
            if not self.session:
                return {"status": "unhealthy", "reason": "No session initialized"}
            
            async with self.session.get(
                f"{self.api_endpoint}/health"
            ) as response:
                if response.status == 200:
                    return {"status": "healthy", "response_time_ms": 0}
                else:
                    return {"status": "unhealthy", "reason": f"HTTP {response.status}"}
                    
        except Exception as e:
            return {"status": "unhealthy", "reason": str(e)}
    
    def _format_virtue_data_for_ai(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Format virtue data for AI system consumption"""
        return {
            "timestamp": datetime.now().isoformat(),
            "virtue_metrics": data.get("virtue_strengths", {}),
            "development_trends": data.get("development_patterns", {}),
            "integration_score": data.get("virtue_integration_score", 0.0),
            "recommendations": data.get("improvement_recommendations", [])
        }
    
    def _parse_ai_virtue_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Parse virtue data received from AI system"""
        return {
            "ai_recommendations": data.get("recommendations", []),
            "predicted_development": data.get("predictions", {}),
            "anomaly_alerts": data.get("anomalies", []),
            "performance_insights": data.get("insights", {})
        }
    
    async def close(self):
        """Close the integration"""
        if self.session:
            await self.session.close()
            self.session = None

class DatabaseIntegration(VirtueIntegrationProtocol):
    """Integration with external databases"""
    
    def __init__(self):
        self.config = {}
        self.connection_pool = None
        self.logger = logging.getLogger(__name__)
    
    async def initialize_integration(self, config: Dict[str, Any]) -> bool:
        """Initialize database integration"""
        try:
            self.config = config
            
            # Initialize connection pool based on database type
            db_type = config.get("db_type", "postgresql")
            
            if db_type == "postgresql":
                import asyncpg
                self.connection_pool = await asyncpg.create_pool(
                    config["connection_string"],
                    min_size=2,
                    max_size=10,
                    command_timeout=60
                )
            else:
                raise ValueError(f"Unsupported database type: {db_type}")
            
            # Test connection
            health_status = await self.health_check()
            return health_status.get("status") == "healthy"
            
        except Exception as e:
            self.logger.error(f"Failed to initialize database integration: {e}")
            return False
    
    async def send_virtue_data(self, data: Dict[str, Any]) -> bool:
        """Send virtue data to external database"""
        try:
            if not self.connection_pool:
                return False
            
            async with self.connection_pool.acquire() as conn:
                # Insert virtue data into external database
                await self._insert_virtue_data(conn, data)
                
            self.logger.debug("Virtue data sent to external database")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to send virtue data to database: {e}")
            return False
    
    async def receive_virtue_data(self) -> Optional[Dict[str, Any]]:
        """Receive virtue data from external database"""
        try:
            if not self.connection_pool:
                return None
            
            async with self.connection_pool.acquire() as conn:
                # Query external database for virtue data
                data = await self._query_virtue_data(conn)
                return data
                
        except Exception as e:
            self.logger.error(f"Failed to receive virtue data from database: {e}")
            return None
    
    async def health_check(self) -> Dict[str, Any]:
        """Check health of database integration"""
        try:
            if not self.connection_pool:
                return {"status": "unhealthy", "reason": "No connection pool"}
            
            async with self.connection_pool.acquire() as conn:
                # Simple query to test connection
                await conn.fetchval("SELECT 1")
                
            return {"status": "healthy"}
            
        except Exception as e:
            return {"status": "unhealthy", "reason": str(e)}
    
    async def _insert_virtue_data(self, conn, data: Dict[str, Any]):
        """Insert virtue data into external database"""
        # Example implementation - would be customized based on external schema
        query = """
        INSERT INTO external_virtue_data (
            agent_id, virtue_type, strength_value, 
            assessment_timestamp, integration_score, metadata
        ) VALUES ($1, $2, $3, $4, $5, $6)
        """
        
        virtue_strengths = data.get("virtue_strengths", {})
        for virtue_type, strength in virtue_strengths.items():
            await conn.execute(
                query,
                data.get("agent_id"),
                virtue_type,
                strength,
                datetime.now(),
                data.get("virtue_integration_score", 0.0),
                json.dumps(data.get("metadata", {}))
            )
    
    async def _query_virtue_data(self, conn) -> Optional[Dict[str, Any]]:
        """Query virtue data from external database"""
        # Example implementation
        query = """
        SELECT agent_id, virtue_type, strength_value, assessment_timestamp
        FROM external_virtue_data
        WHERE assessment_timestamp > $1
        ORDER BY assessment_timestamp DESC
        LIMIT 100
        """
        
        since_timestamp = datetime.now() - timedelta(hours=24)
        results = await conn.fetch(query, since_timestamp)
        
        if results:
            return {
                "external_virtue_data": [dict(row) for row in results],
                "retrieved_at": datetime.now()
            }
        
        return None
    
    async def close(self):
        """Close the integration"""
        if self.connection_pool:
            await self.connection_pool.close()
            self.connection_pool = None

class MessageQueueIntegration(VirtueIntegrationProtocol):
    """Integration with message queue systems (RabbitMQ, Kafka, etc.)"""
    
    def __init__(self):
        self.config = {}
        self.connection = None
        self.channel = None
        self.logger = logging.getLogger(__name__)
        self.queue_name = None
    
    async def initialize_integration(self, config: Dict[str, Any]) -> bool:
        """Initialize message queue integration"""
        try:
            self.config = config
            self.queue_name = config.get("queue_name", "virtue_events")
            
            # Initialize connection based on queue type
            queue_type = config.get("queue_type", "rabbitmq")
            
            if queue_type == "rabbitmq":
                import aio_pika
                
                self.connection = await aio_pika.connect_robust(
                    config["connection_string"]
                )
                self.channel = await self.connection.channel()
                
                # Declare queue
                await self.channel.declare_queue(
                    self.queue_name, 
                    durable=True
                )
                
            else:
                raise ValueError(f"Unsupported queue type: {queue_type}")
            
            # Test connection
            health_status = await self.health_check()
            return health_status.get("status") == "healthy"
            
        except Exception as e:
            self.logger.error(f"Failed to initialize message queue integration: {e}")
            return False
    
    async def send_virtue_data(self, data: Dict[str, Any]) -> bool:
        """Send virtue data to message queue"""
        try:
            if not self.channel:
                return False
            
            # Format message
            message_body = json.dumps({
                "timestamp": datetime.now().isoformat(),
                "data": data,
                "source": "virtue_tracking_engine"
            })
            
            import aio_pika
            message = aio_pika.Message(
                message_body.encode(),
                delivery_mode=aio_pika.DeliveryMode.PERSISTENT
            )
            
            # Send to queue
            await self.channel.default_exchange.publish(
                message,
                routing_key=self.queue_name
            )
            
            self.logger.debug(f"Virtue data sent to queue: {self.queue_name}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to send virtue data to queue: {e}")
            return False
    
    async def receive_virtue_data(self) -> Optional[Dict[str, Any]]:
        """Receive virtue data from message queue"""
        try:
            if not self.channel:
                return None
            
            # Get queue
            queue = await self.channel.get_queue(self.queue_name)
            
            # Get message (non-blocking)
            message = await queue.get(no_ack=False, timeout=1.0)
            
            if message:
                # Parse message
                data = json.loads(message.body.decode())
                
                # Acknowledge message
                message.ack()
                
                return data.get("data")
            
            return None
            
        except Exception as e:
            if "timeout" not in str(e).lower():
                self.logger.error(f"Failed to receive virtue data from queue: {e}")
            return None
    
    async def health_check(self) -> Dict[str, Any]:
        """Check health of message queue integration"""
        try:
            if not self.connection or self.connection.is_closed:
                return {"status": "unhealthy", "reason": "No connection"}
            
            if not self.channel or self.channel.is_closed:
                return {"status": "unhealthy", "reason": "No channel"}
            
            return {"status": "healthy"}
            
        except Exception as e:
            return {"status": "unhealthy", "reason": str(e)}
    
    async def close(self):
        """Close the integration"""
        if self.channel:
            await self.channel.close()
            self.channel = None
        
        if self.connection:
            await self.connection.close()
            self.connection = None

class WebhookIntegration(VirtueIntegrationProtocol):
    """Integration via webhooks"""
    
    def __init__(self):
        self.config = {}
        self.session = None
        self.logger = logging.getLogger(__name__)
        self.webhook_url = None
        self.secret_key = None
    
    async def initialize_integration(self, config: Dict[str, Any]) -> bool:
        """Initialize webhook integration"""
        try:
            self.config = config
            self.webhook_url = config.get("webhook_url")
            self.secret_key = config.get("secret_key")
            
            if not self.webhook_url:
                raise ValueError("Missing required configuration: webhook_url")
            
            # Initialize HTTP session
            import aiohttp
            self.session = aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=30)
            )
            
            # Test webhook
            health_status = await self.health_check()
            return health_status.get("status") == "healthy"
            
        except Exception as e:
            self.logger.error(f"Failed to initialize webhook integration: {e}")
            return False
    
    async def send_virtue_data(self, data: Dict[str, Any]) -> bool:
        """Send virtue data via webhook"""
        try:
            if not self.session:
                return False
            
            # Prepare webhook payload
            payload = {
                "timestamp": datetime.now().isoformat(),
                "event_type": "virtue_data_update",
                "data": data
            }
            
            # Add signature if secret key provided
            headers = {"Content-Type": "application/json"}
            if self.secret_key:
                import hmac
                import hashlib
                
                signature = hmac.new(
                    self.secret_key.encode(),
                    json.dumps(payload).encode(),
                    hashlib.sha256
                ).hexdigest()
                
                headers["X-Virtue-Signature"] = f"sha256={signature}"
            
            # Send webhook
            async with self.session.post(
                self.webhook_url,
                json=payload,
                headers=headers
            ) as response:
                if 200 <= response.status < 300:
                    self.logger.debug("Virtue data sent via webhook successfully")
                    return True
                else:
                    self.logger.error(f"Webhook returned status {response.status}")
                    return False
                    
        except Exception as e:
            self.logger.error(f"Failed to send virtue data via webhook: {e}")
            return False
    
    async def receive_virtue_data(self) -> Optional[Dict[str, Any]]:
        """Webhooks are typically one-way, so this returns None"""
        return None
    
    async def health_check(self) -> Dict[str, Any]:
        """Check health of webhook integration"""
        try:
            if not self.session:
                return {"status": "unhealthy", "reason": "No session initialized"}
            
            # Send test ping
            test_payload = {
                "timestamp": datetime.now().isoformat(),
                "event_type": "health_check",
                "data": {"test": True}
            }
            
            async with self.session.post(
                self.webhook_url,
                json=test_payload,
                headers={"Content-Type": "application/json"}
            ) as response:
                if 200 <= response.status < 300:
                    return {"status": "healthy"}
                else:
                    return {"status": "unhealthy", "reason": f"HTTP {response.status}"}
                    
        except Exception as e:
            return {"status": "unhealthy", "reason": str(e)}
    
    async def close(self):
        """Close the integration"""
        if self.session:
            await self.session.close()
            self.session = None

# Integration factory for creating integrations
class VirtueIntegrationFactory:
    """Factory for creating virtue integrations"""
    
    @staticmethod
    def create_integration(integration_type: str) -> VirtueIntegrationProtocol:
        """Create integration instance based on type"""
        
        integration_map = {
            "ai_system": AISystemIntegration,
            "database": DatabaseIntegration,
            "message_queue": MessageQueueIntegration,
            "webhook": WebhookIntegration
        }
        
        integration_class = integration_map.get(integration_type)
        if not integration_class:
            raise ValueError(f"Unknown integration type: {integration_type}")
        
        return integration_class()

# Example usage and configuration
async def setup_virtue_integrations():
    """Example setup of virtue tracking integrations"""
    
    # Create integration manager
    integration_manager = VirtueIntegrationManager()
    
    # Register AI system integration
    ai_integration = VirtueIntegrationFactory.create_integration("ai_system")
    await integration_manager.register_integration(
        "external_ai_system",
        ai_integration,
        {
            "api_endpoint": "https://ai-system.example.com/api/v1",
            "api_key": "your-api-key-here"
        }
    )
    
    # Register database integration
    db_integration = VirtueIntegrationFactory.create_integration("database")
    await integration_manager.register_integration(
        "analytics_db",
        db_integration,
        {
            "db_type": "postgresql",
            "connection_string": "postgresql://user:pass@host:5432/analytics_db"
        }
    )
    
    # Register webhook integration
    webhook_integration = VirtueIntegrationFactory.create_integration("webhook")
    await integration_manager.register_integration(
        "notification_webhook",
        webhook_integration,
        {
            "webhook_url": "https://notifications.example.com/webhook",
            "secret_key": "webhook-secret-key"
        }
    )
    
    # Start processing
    await integration_manager.start_integration_processing()
    
    return integration_manager
