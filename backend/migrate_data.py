import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv
from pathlib import Path
import os, uuid
from datetime import datetime
import pytz

load_dotenv(Path(__file__).parent / '.env')
MONGO_URL = os.environ.get('MONGO_URL')
DB_NAME = os.environ.get('DB_NAME', 'knots_wedding_crm')
client = AsyncIOMotorClient(MONGO_URL)
db = client[DB_NAME]
JAKARTA_TZ = pytz.timezone('Asia/Jakarta')

async def migrate():
    # Update existing projects: status string -> integer 0
    result = await db.projects.update_many(
        {"status": {"$type": "string"}},
        {"$set": {"status": 0}}
    )
    print(f"Updated {result.modified_count} projects status to integer")

    # Update existing invitations: add status=0 if missing
    result = await db.invitation_projects.update_many(
        {"status": {"$exists": False}},
        {"$set": {"status": 0}}
    )
    print(f"Updated {result.modified_count} invitations with status field")

    # Clear old categories and subcategories
    await db.categories.delete_many({})
    await db.subcategories.delete_many({})
    print("Cleared old categories and subcategories")

    # Seed new data
    default_data = {
        "BRIDE": ["Wedding Gown", "MUA + Hairstylist", "Hairpiece", "Heels", "Robe", "Hand Bouquet"],
        "GROOM": ["Suit + Shirt + Trousers + Tie", "Shoe", "Belt", "Parfum", "Hairstylist", "Corsage"],
        "HOLY MATRIMONY": ["Place", "Holy Matrimony Decoration", "Persembahan", "Choir", "Stipendium"],
        "RECEPTION": ["Venue", "Catering", "Venue + Catering", "Reception Decoration", "Lighting", "Entertainment", "Master of Ceremony (MC)", "Wedding Cake", "Invitation", "E-Invitation", "E-Guest Book", "Usher", "Guest Star", "LED Screen", "Souvenir"],
        "MOM OF GROOM": ["Morning Dress", "Night Dress", "Shoe"],
        "SISTER OF GROOM": ["Morning Dress", "Night Dress", "Shoe"],
        "FATHER OF GROOM": ["Suit + Shirt + Trousers + Tie", "Shoe", "Belt", "Hairstylist"],
        "BROTHER OF GROOM": ["Suit + Shirt + Trousers + Tie", "Shoe", "Belt", "Hairstylist"],
        "OTHERS": ["Wedding Car", "Photographer + Videographer", "Candid Photographer", "Wedding Content Creator (WCC)"]
    }

    now = datetime.now(JAKARTA_TZ).isoformat()
    for cat_name, subcats in default_data.items():
        cat_id = str(uuid.uuid4())
        await db.categories.insert_one({
            "id": cat_id,
            "name": cat_name,
            "description": f"{cat_name} related items",
            "created_at": now
        })
        for sub_name in subcats:
            await db.subcategories.insert_one({
                "id": str(uuid.uuid4()),
                "category_id": cat_id,
                "name": sub_name,
                "description": "",
                "created_at": now
            })

    cat_count = await db.categories.count_documents({})
    sub_count = await db.subcategories.count_documents({})
    print(f"Seeded {cat_count} categories with {sub_count} subcategories")

    client.close()

asyncio.run(migrate())
