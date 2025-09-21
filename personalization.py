from pymongo import MongoClient, errors
import datetime as dt

try:
    client = MongoClient("mongodb://localhost:27017", serverSelectionTimeoutMS=2000)
    client.admin.command("ping")  # test connection
    db = client["chat_db"]
    profiles = db["user_profiles"]
    MONGO_AVAILABLE = True
except errors.ServerSelectionTimeoutError:
    print("⚠️ MongoDB not available, running without personalization.")
    MONGO_AVAILABLE = False

def get_profile(user_id: str) -> dict:
    if not MONGO_AVAILABLE:
        return {}
    return profiles.find_one({"user_id": user_id}) or {}

def upsert_profile(user_id: str, **updates):
    if not MONGO_AVAILABLE:
        return
    profiles.update_one(
        {"user_id": user_id},
        {"$set": {**updates, "updated_at": dt.datetime.utcnow()}},
        upsert=True
    )

def build_system_prompt(profile: dict) -> str:
    style = profile.get("style", "concise bullet points")
    return f"You are a grounded assistant. Use {style} style."
