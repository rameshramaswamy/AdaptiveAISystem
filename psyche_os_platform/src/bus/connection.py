import aio_pika
import os
from ..core.config import settings

class RabbitMQManager:
    _connection = None
    _channel = None

    @classmethod
    async def get_connection(cls):
        if not cls._connection:
            rabbitmq_url = os.getenv("RABBITMQ_URL", "amqp://guest:guest@localhost:5672/")
            cls._connection = await aio_pika.connect_robust(rabbitmq_url)
        return cls._connection

    @classmethod
    async def get_channel(cls):
        if not cls._channel:
            connection = await cls.get_connection()
            cls._channel = await connection.channel()
            # QoS: Only process 1 heavy task at a time per worker
            await cls._channel.set_qos(prefetch_count=1) 
        return cls._channel
    
    @classmethod
    async def setup_queues(cls):
        """
        Enterprise Config: Setup Queue + Dead Letter Exchange (DLX)
        """
        channel = await cls.get_channel()
        
        # 1. Declare DLX (Where failed messages go)
        dlx = await channel.declare_exchange("dlx", aio_pika.ExchangeType.DIRECT)
        dlq = await channel.declare_queue("psyche_dlq", durable=True)
        await dlq.bind(dlx, routing_key="task_failed")
        
        # 2. Declare Main Exchange & Queue
        # x-dead-letter-exchange: If task crashes 3 times, send to DLX
        args = {
            "x-dead-letter-exchange": "dlx",
            "x-dead-letter-routing-key": "task_failed",
            "x-max-priority": 10 
        }
        
        queue = await channel.declare_queue("psyche_tasks", durable=True, arguments=args)
        return queue