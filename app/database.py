import motor.motor_asyncio
from beanie import init_beanie

from app.core.config import settings
from app.models.transaction import Transaction
from app.models.user import User


async def connect_db():
    client = motor.motor_asyncio.AsyncIOMotorClient(settings.MONGODB_URL)
    await init_beanie(
        database=client[settings.DATABASE_NAME],
        document_models=[User, Transaction],
    )


async def close_db():
    pass  # Motor closes connections automatically on garbage collection
