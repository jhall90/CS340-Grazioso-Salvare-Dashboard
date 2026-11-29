"""
Seeds the rescue_profiles collection with the three rescue types the dashboard filters on.

The breeds, sex, and age ranges are the same values that were hard-coded in the original notebook. Safe to run more than once, since each profile is replaced by its _id.
"""
import os
from CRUD_Python_Module import AnimalShelter

PROFILES = [
    {
        "_id": "water",
        "label": "Water Rescue",
        "order": 1,
        "animal_type": "Dog",
        "breeds": ["Labrador Retriever Mix", "Chesa Bay Retr Mix", "Newfoundland Mix"],
        "sex": "Intact Female",
        "min_weeks": 26,
        "max_weeks": 156,
    },
    {
        "_id": "mountain",
        "label": "Mountain Rescue",
        "order": 2,
        "animal_type": "Dog",
        "breeds": ["German Shepherd", "German Shepherd Mix", "German Shepherd Dog", "Alaskan Malamute", "Old English Sheepdog", "Siberian Husky", "Siberian Husky Mix", "Rottweiler"],
        "sex": "Intact Male",
        "min_weeks": 26,
        "max_weeks": 156,
    },
    {
        "_id": "disaster",
        "label": "Disaster Rescue",
        "order": 3,
        "animal_type": "Dog",
        "breeds": ["Doberman Pinscher", "German Shepherd", "German Shepherd Mix", "German Shepherd Dog", "Golden Retriever Mix", "Bloodhound", "Rottweiler"],
        "sex": "Intact Male",
        "min_weeks": 20,
        "max_weeks": 300,
    },
]


def main():
    shelter = AnimalShelter(os.environ.get("AAC_USER"), os.environ.get("AAC_PASS"))
    profiles = shelter.database["rescue_profiles"]

    for profile in PROFILES:
        profiles.replace_one({"_id": profile["_id"]}, profile, upsert=True)

    print(f"Rescue profiles: {profiles.count_documents({})}")
    for p in profiles.find().sort("order", 1):
        print(f"  {p['_id']}: {len(p['breeds'])} breeds, {p['sex']}, {p['min_weeks']} to {p['max_weeks']} weeks")


if __name__ == "__main__":
    main()