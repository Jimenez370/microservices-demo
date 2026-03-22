import aio_pika
import json
import os

RABBITMQ_URL = os.getenv("RABBITMQ_URL", "amqp://guest:guest@rabbitmq:5672/")

async def publish_customer_created(customer_data: dict):
    connection = await aio_pika.connect_robust(RABBITMQ_URL)
    async with connection:
        channel = await connection.channel()
        exchange = await channel.declare_exchange("customer_events", aio_pika.ExchangeType.TOPIC)
        message = aio_pika.Message(body=json.dumps(customer_data).encode())
        await exchange.publish(message, routing_key="customer.created")
