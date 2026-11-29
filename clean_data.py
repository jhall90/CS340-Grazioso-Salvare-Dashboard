"""
One-time data cleanup for the animals collection, found by the create_validator.py dry run.

1. Names that the CSV import saved as numbers (for example 128) are converted back to strings.
2. Ages in weeks below zero are set to 0, matching the source's own age_upon_outcome text of "0 years" (the birth date was recorded after the outcome date).

Run with no arguments for a dry run. Run with --apply to make the changes.
"""
import os
import sys
from pymongo import UpdateOne
from CRUD_Python_Module import AnimalShelter


def as_text(value):
    # 128 or 128.0 become "128" so no ".0" is added to a name
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)


def main():
    apply_changes = "--apply" in sys.argv
    shelter = AnimalShelter(os.environ.get("AAC_USER"), os.environ.get("AAC_PASS"))
    animals = shelter.collection

    numeric_names = list(animals.find({"name": {"$type": "number"}}, {"name": 1}))
    negative_ages = list(animals.find({"age_upon_outcome_in_weeks": {"$lt": 0}}, {"animal_id": 1, "age_upon_outcome_in_weeks": 1}))

    print(f"Numeric names to convert: {len(numeric_names)}")
    for doc in numeric_names[:5]:
        print(f"  {doc['name']!r} -> {as_text(doc['name'])!r}")
    print(f"Negative ages to set to 0: {len(negative_ages)}")
    for doc in negative_ages:
        print(f"  {doc['animal_id']}: {doc['age_upon_outcome_in_weeks']}")

    if not apply_changes:
        print("Dry run only. Run again with --apply to make these changes.")
        return

    if numeric_names:
        operations = [UpdateOne({"_id": d["_id"]}, {"$set": {"name": as_text(d["name"])}}) for d in numeric_names]
        result = animals.bulk_write(operations)
        print(f"Names converted: {result.modified_count}")

    # Uses the CRUD module's own update method, which now refuses an empty query
    fixed = shelter.update({"age_upon_outcome_in_weeks": {"$lt": 0}}, {"$set": {"age_upon_outcome_in_weeks": 0.0}})
    print(f"Ages fixed: {fixed}")


if __name__ == "__main__":
    main()