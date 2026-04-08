from dotenv import load_dotenv
import os
load_dotenv()

class Config:
    MONGO_URI               = os.environ.get("MONGO_URI", "mongodb://localhost:27017")
    DB_NAME                 = os.environ.get("DB_NAME", "food_delivery")

    JWT_SECRET_KEY          = os.environ.get("JWT_SECRET_KEY", "your-secret-key")
    JWT_ALGORITHM           = os.environ.get("JWT_ALGORITHM", "HS256")
    ACCESS_TOKEN_EXPIRE_MIN = int(os.environ.get("ACCESS_TOKEN_EXPIRE_MIN", 60))

    CLOUDINARY_CLOUD_NAME   = os.environ.get("CLOUDINARY_CLOUD_NAME", "drb3mxfw7")
    CLOUDINARY_API_KEY      = os.environ.get("CLOUDINARY_API_KEY", "851695562382989")
    CLOUDINARY_API_SECRET   = os.environ.get("CLOUDINARY_API_SECRET","N7RuuHGpSEB7qivY1ZQPoia67kY")

    REDIS_URL               = os.environ.get("REDIS_URL", "redis://default:Aaq6BmYwtlsuLwUAjJrBDieWfF2d8EuP@redis-15655.c244.us-east-1-2.ec2.cloud.redislabs.com:15655")

config = Config()