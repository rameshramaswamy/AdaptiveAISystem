import asyncio
import aio_pika
import json
from ...bus.connection import RabbitMQManager
from .storage import DataLake

class InteractionLogger:
    def __init__(self):
        self.lake = DataLake()

    async def start(self):
        print("💾 Interaction Logger Started...")
        queue = await RabbitMQManager.setup_queues()
        # In a real setup, we'd bind a separate queue for logs to a 'fanout' exchange
        # For simplicity, we assume the Orchestrator publishes to 'psyche_logs'
        
        # Note: We need to define this specific queue logic in RabbitMQManager 
        # or reuse the existing task queue with a different routing key.
        # Here we simulate listening to a dedicated logging channel.
        
        channel = await RabbitMQManager.get_channel()
        log_queue = await channel.declare_queue("psyche_logs", durable=True)
        
        await log_queue.consume(self.process_log)
        await asyncio.Future() # Keep running

    async def process_log(self, message: aio_pika.IncomingMessage):
        async with message.process():
            data = json.loads(message.body)
            # Save to Data Lake
            await self.lake.save_interaction(data)