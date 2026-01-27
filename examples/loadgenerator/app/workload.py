"""
Workload Generator - Creates background load for testing.

Generates realistic traffic patterns to the load generator API.
"""
import asyncio
import random
from typing import Optional

import httpx
import structlog


class WorkloadGenerator:
    """Generates background workload by making requests to the API."""
    
    def __init__(
        self,
        base_url: str = "http://localhost:8000",
        interval: int = 5,
        logger: Optional[structlog.BoundLogger] = None,
    ):
        """
        Initialize workload generator.
        
        Args:
            base_url: Base URL of the API to call
            interval: Seconds between workload batches
            logger: Logger instance
        """
        self.base_url = base_url
        self.interval = interval
        self.logger = logger or structlog.get_logger()
        self.running = False
    
    async def run(self):
        """Run the workload generator continuously."""
        self.running = True
        self.logger.info("workload_generator_started", base_url=self.base_url, interval=self.interval)
        
        while self.running:
            try:
                await self._generate_workload()
                await asyncio.sleep(self.interval)
            except asyncio.CancelledError:
                self.logger.info("workload_generator_cancelled")
                break
            except Exception as e:
                self.logger.error("workload_generation_error", error=str(e))
                await asyncio.sleep(self.interval)
    
    async def _generate_workload(self):
        """Generate a batch of requests."""
        async with httpx.AsyncClient(base_url=self.base_url, timeout=10.0) as client:
            tasks = []
            
            # Generate various types of requests
            num_requests = random.randint(5, 15)
            
            for _ in range(num_requests):
                request_type = random.choices(
                    ["list_users", "create_user", "list_orders", "create_order", "list_products"],
                    weights=[0.3, 0.1, 0.25, 0.15, 0.2],
                )[0]
                
                task = self._make_request(client, request_type)
                tasks.append(task)
            
            # Execute requests concurrently
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # Count successes and failures
            successes = sum(1 for r in results if not isinstance(r, Exception) and r)
            failures = len(results) - successes
            
            self.logger.info(
                "workload_batch_completed",
                total=len(results),
                successes=successes,
                failures=failures,
            )
    
    async def _make_request(self, client: httpx.AsyncClient, request_type: str) -> bool:
        """Make a single request based on type."""
        try:
            if request_type == "list_users":
                response = await client.get("/api/users")
            
            elif request_type == "create_user":
                user_data = {
                    "name": f"User {random.randint(1000, 9999)}",
                    "email": f"user{random.randint(1000, 9999)}@example.com",
                }
                response = await client.post("/api/users", json=user_data)
            
            elif request_type == "list_orders":
                response = await client.get("/api/orders")
            
            elif request_type == "create_order":
                order_data = {
                    "user_id": f"user_{random.randint(1, 100)}",
                    "items": [
                        {
                            "product_id": f"prod_{random.randint(1, 10)}",
                            "quantity": random.randint(1, 5),
                        }
                    ],
                    "total": round(random.uniform(10.0, 500.0), 2),
                }
                response = await client.post("/api/orders", json=order_data)
            
            elif request_type == "list_products":
                response = await client.get("/api/products")
            
            else:
                return False
            
            # Check response
            if response.status_code in [200, 201]:
                return True
            else:
                self.logger.warning(
                    "request_failed",
                    request_type=request_type,
                    status_code=response.status_code,
                )
                return False
        
        except httpx.TimeoutException:
            self.logger.warning("request_timeout", request_type=request_type)
            return False
        except Exception as e:
            self.logger.error("request_error", request_type=request_type, error=str(e))
            return False
