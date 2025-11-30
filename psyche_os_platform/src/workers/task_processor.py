import asyncio
import aio_pika
import json
import logging
import random
from ..bus.connection import RabbitMQManager

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("Worker")

async def process_task(message: aio_pika.IncomingMessage):
    async with message.process(ignore_processed=True): # Manually handle ack/nack
        data = json.loads(message.body)
        task_id = data.get('task_id')
        retries = message.headers.get("x-retries", 0)

        logger.info(f"⚙️ Processing {task_id} (Attempt {retries + 1})")
        
        if not await redis.set(lock_key, "1", ex=3600, nx=True):
            logger.warning(f"⚠️ Task {task_id} already processed (Idempotency Hit). Acking.")
            await message.ack()
            return

        try:
            # ... Task Logic (e.g., Analyze PDF) ...
            if random.random() < 0.3: # Simulate sporadic failure
                raise Exception("Random Service Flake")
            result_payload = {
                "type": "task_complete",
                "task_id": task_id,
                "summary": "Document analysis complete. Sentiment is Positive."
            }

           # OPTIMIZATION: Push to Redis Pub/Sub
            # We reuse the Redis connection from Memory module or create new
            redis_client = await get_redis_connection() 
            await redis_client.publish(
                f"user_events:{data['user_id']}", 
                json.dumps(result_payload)
            )
            
            logger.info(f"✅ Notification sent to user {data['user_id']}")
            await message.ack()

        except Exception as e:
            logger.error(f"❌ Failed: {e}")
            
            if retries < 5:
                # OPTIMIZATION: Exponential Backoff + Jitter
                # Delay = 2^retries + random_ms
                delay = (2 ** retries) + (random.randint(0, 1000) / 1000)
                logger.warning(f"⚠️ Retrying in {delay:.2f}s...")
                await asyncio.sleep(delay)
                
                # Republish with incremented retry count
                # Note: RabbitMQ Native implementation can also be used via Dead Letter headers,
                # but application-level delay is safer for keeping queues clean.
                await _republish_with_delay(message, retries + 1)
                await message.ack() # Ack original, new one is in queue
            else:
                logger.critical(f"💀 Task died after 5 attempts. Sending to DLQ.")
                await message.reject(requeue=False) # Sends to DLX configured in connection.py

async def _republish_with_delay(original_msg, new_retry_count):
    channel = await RabbitMQManager.get_channel()
    await channel.default_exchange.publish(
        aio_pika.Message(
            body=original_msg.body,
            headers={"x-retries": new_retry_count},
            delivery_mode=aio_pika.DeliveryMode.PERSISTENT
        ),
        routing_key=original_msg.routing_key
    )