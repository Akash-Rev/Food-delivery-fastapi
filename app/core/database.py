from motor.motor_asyncio import AsyncIOMotorClient
from app.core.config import config

class Database:
    client: AsyncIOMotorClient = None
    db = None

async def connect_db():
    Database.client = AsyncIOMotorClient(config.MONGO_URI)
    Database.db = Database.client[config.DB_NAME]
    print("MongoDB connected successfully")

async def close_db():
    if Database.client:
        Database.client.close()
        print("MongoDB closed successfully")

# One function per collection — same pattern you already know
def get_users_collection():
    return Database.db["users"]

def get_restaurants_collection():
    return Database.db["restaurants"]

def get_menus_collection():
    return Database.db["menus"]

def get_orders_collection():
    return Database.db["orders"]

def get_deliveries_collection():
    return Database.db["deliveries"]

def get_delivery_partners_collection():
    return Database.db["delivery_partners"]

def get_reviews_collection():
    return Database.db["reviews"]

def get_promotions_collection():
    return Database.db["promotions"]