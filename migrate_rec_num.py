"""
One-time migration for the animals collection.

The original CSV import created the record number under a blank field name ("") instead of rec_num. 
This script moves that value into rec_num, numbers any documents that have neither, and seeds the counter that next_record_number() uses.

Run with no arguments for a dry run that only reports what it would do.
Run with --apply to make the changes.
"""
import os
import sys
from pymongo import ReplaceOne
from CRUD_Python_Module import AnimalShelter

BLANK = ""


def to_whole_number(value):
    # Accepts 12, 12.0, or "12" but rejects 12.5 or "abc"
    number = int(float(value))
    if float(value) != number:
        raise ValueError(f"{value!r} is not a whole number")
    return number


def main():
    apply_changes = "--apply" in sys.argv
    shelter = AnimalShelter(os.environ.get("AAC_USER"), os.environ.get("AAC_PASS"))
    animals = shelter.collection
    counters = shelter.database["counters"]

    docs = list(animals.find({}))
    with_rec = [d for d in docs if "rec_num" in d]
    with_blank = [d for d in docs if BLANK in d and "rec_num" not in d]
    with_neither = [d for d in docs if BLANK not in d and "rec_num" not in d]

    print(f"Total documents:       {len(docs)}")
    print(f"Already have rec_num:  {len(with_rec)}")
    print(f"Have blank field:      {len(with_blank)}")
    print(f"Have neither:          {len(with_neither)}")

    try:
        blank_values = [to_whole_number(d[BLANK]) for d in with_blank]
    except (TypeError, ValueError) as e:
        print("Stopping without changes:", e)
        return

    existing = [d["rec_num"] for d in with_rec]
    all_numbers = blank_values + existing
    if len(all_numbers) != len(set(all_numbers)):
        print("Stopping without changes: duplicate record numbers found")
        return
    if blank_values:
        print(f"Blank field range:     {min(blank_values)} to {max(blank_values)}")

    operations = []

    # Move the blank field value into rec_num
    for doc, number in zip(with_blank, blank_values):
        doc.pop(BLANK)
        doc["rec_num"] = number
        operations.append(ReplaceOne({"_id": doc["_id"]}, doc))

    # Remove any leftover blank field from documents that already have rec_num
    for doc in with_rec:
        if BLANK in doc:
            doc.pop(BLANK)
            operations.append(ReplaceOne({"_id": doc["_id"]}, doc))

    # Give documents with no number the next numbers in sequence
    next_number = max(all_numbers, default=0) + 1
    for doc in with_neither:
        doc["rec_num"] = next_number
        operations.append(ReplaceOne({"_id": doc["_id"]}, doc))
        next_number += 1

    highest = next_number - 1
    print(f"Documents to rewrite:  {len(operations)}")
    print(f"Counter will start at: {highest} (next insert gets {highest + 1})")

    if not apply_changes:
        print("Dry run only. Run again with --apply to make these changes.")
        return

    if operations:
        result = animals.bulk_write(operations, ordered=False)
        print(f"Rewritten:             {result.modified_count}")
    counters.update_one({"_id": "animals"}, {"$set": {"seq": highest}}, upsert=True)

    # Verify
    remaining_blank = sum(1 for d in animals.find({}) if BLANK in d)
    missing_rec = animals.count_documents({"rec_num": {"$exists": False}})
    print(f"Blank fields left:     {remaining_blank}")
    print(f"Missing rec_num:       {missing_rec}")


if __name__ == "__main__":
    main()