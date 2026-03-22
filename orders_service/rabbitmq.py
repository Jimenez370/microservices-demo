import aio_pika
import json
import os
import asyncio

RABBITMQ_URL = os.getenv("RABBITMQ_URL", "amqp://guest:guest@rabbitmq:5672/")

async def consume_customer_events():
    while True:
        try:
            connection = await aio_pika.connect_robust(RABBITMQ_URL)
            async with connection:
                channel = await connection.channel()
                exchange = await channel.declare_exchange("customer_events", aio_pika.ExchangeType.TOPIC)
                queue = await channel.declare_queue("orders_customer_events", durable=True)
                await queue.bind(exchange, routing_key="customer.created")

                async with queue.iterator() as q_iter:
                    async for message in q_iter:
                        async with message.process():
                            body = json.loads(message.body.decode())
                            print(f"📩 Received customer.created: {body}")
        except Exception as e:
            print(f"⚠️ RabbitMQ connection failed: {e}. Retrying in 5 seconds...")
            await asyncio.sleep(5)
