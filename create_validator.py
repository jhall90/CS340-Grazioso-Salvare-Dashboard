"""
Adds a $jsonSchema validator to the animals collection.

Run with no arguments for a dry run that checks every existing document against each rule and reports violations without changing anything.
Run with --apply to attach the validator to the collection.
"""
import os
import sys
from CRUD_Python_Module import AnimalShelter

REQUIRED = [
    "rec_num", "animal_id", "animal_type", "breed", "sex_upon_outcome",
    "datetime", "age_upon_outcome_in_weeks",
]

PROPERTIES = {
    "rec_num": {"bsonType": ["int", "long"], "minimum": 1},
    "animal_id": {"bsonType": "string", "pattern": "^A[0-9]{6}$"},
    "animal_type": {"enum": ["Dog", "Cat", "Bird", "Livestock", "Other"]},
    "breed": {"bsonType": "string", "minLength": 1},
    "sex_upon_outcome": {"enum": ["Intact Male", "Intact Female", "Neutered Male", "Spayed Female", "Unknown"]},
    "outcome_type": {"bsonType": "string"},
    "outcome_subtype": {"bsonType": "string"},
    "name": {"bsonType": "string"},
    "color": {"bsonType": "string"},
    "datetime": {"bsonType": "string"},
    "date_of_birth": {"bsonType": "date"},
    "age_upon_outcome_in_weeks": {"bsonType": "number", "minimum": 0},
    "location_lat": {"bsonType": "number", "minimum": -90, "maximum": 90},
    "location_long": {"bsonType": "number", "minimum": -180, "maximum": 180},
}

SCHEMA = {"bsonType": "object", "required": REQUIRED, "properties": PROPERTIES}


def main():
    apply_changes = "--apply" in sys.argv
    shelter = AnimalShelter(os.environ.get("AAC_USER"), os.environ.get("AAC_PASS"))
    animals = shelter.collection

    total = animals.count_documents({})
    print(f"Documents checked: {total}")
    print()

    problems = 0
    for field in REQUIRED:
        missing = animals.count_documents({field: {"$exists": False}})
        if missing:
            print(f"Missing required field {field}: {missing}")
            problems += missing

    for field, rule in PROPERTIES.items():
        # A schema with only this one property checks it only where it exists
        bad = animals.count_documents({"$nor": [{"$jsonSchema": {"properties": {field: rule}}}]})
        if bad:
            sample = animals.find_one({"$nor": [{"$jsonSchema": {"properties": {field: rule}}}]}, {field: 1, "_id": 0})
            print(f"Fails rule for {field}: {bad} (example: {sample})")
            problems += bad

    failing = animals.count_documents({"$nor": [{"$jsonSchema": SCHEMA}]})
    print()
    print(f"Documents failing the full schema: {failing}")

    if failing:
        print("Stopping. Adjust the rules or the data before applying.")
        return
    if not apply_changes:
        print("Dry run only. Run again with --apply to attach the validator.")
        return

    shelter.database.command(
        "collMod", "animals",
        validator={"$jsonSchema": SCHEMA},
        validationLevel="strict",
        validationAction="error",
    )
    print("Validator applied to animals.")


if __name__ == "__main__":
    main()