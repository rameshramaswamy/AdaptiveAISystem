import json
import aio_pika
from .connection import RabbitMQManager
from .events import TaskEvent

@staticmethod
async def publish_task(event: TaskEvent, is_premium: bool = False):
    channel = await RabbitMQManager.get_channel()
    
    # OPTIMIZATION: Set Priority
    priority_level = 10 if is_premium else 1
    
    message = aio_pika.Message(
        body=json.dumps(event.dict()).encode(),
        delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
        priority=priority_level # RabbitMQ puts this at front of queue
    )
    
    await channel.default_exchange.publish(message, routing_key="psyche_tasks")