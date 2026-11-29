"""
Creates the indexes for the animals collection and measures the rescue filter queries with explain(), 
comparing a forced collection scan against the plan MongoDB chooses once the indexes exist.

Safe to run more than once. create_index does nothing if the index already exists.
"""
import os
from CRUD_Python_Module import AnimalShelter

# The same filters the dashboard runs. These move into the rescue_profiles collection in a later step.
RESCUE_QUERIES = {
    "water": {
        "animal_type": "Dog",
        "breed": {"$in": ["Labrador Retriever Mix", "Chesa Bay Retr Mix", "Newfoundland Mix"]},
        "sex_upon_outcome": "Intact Female",
        "age_upon_outcome_in_weeks": {"$gte": 26, "$lte": 156},
    },
    "mountain": {
        "animal_type": "Dog",
        "breed": {"$in": ["German Shepherd", "German Shepherd Mix", "German Shepherd Dog",
                          "Alaskan Malamute", "Old English Sheepdog", "Siberian Husky",
                          "Siberian Husky Mix", "Rottweiler"]},
        "sex_upon_outcome": "Intact Male",
        "age_upon_outcome_in_weeks": {"$gte": 26, "$lte": 156},
    },
    "disaster": {
        "animal_type": "Dog",
        "breed": {"$in": ["Doberman Pinscher", "German Shepherd", "German Shepherd Mix",
                          "German Shepherd Dog", "Golden Retriever Mix", "Bloodhound",
                          "Rottweiler"]},
        "sex_upon_outcome": "Intact Male",
        "age_upon_outcome_in_weeks": {"$gte": 20, "$lte": 300},
    },
}


def plan_stages(plan):
    # Walk the winning plan and collect stage names, e.g. FETCH > IXSCAN
    names = []
    if isinstance(plan, dict):
        if "stage" in plan:
            names.append(plan["stage"])
        for value in plan.values():
            names += plan_stages(value)
    elif isinstance(plan, list):
        for value in plan:
            names += plan_stages(value)
    return names


def measure(animals, query, force_scan=False):
    cursor = animals.find(query)
    if force_scan:
        cursor = cursor.hint([("$natural", 1)])
    explain = cursor.explain()
    stats = explain["executionStats"]
    return {
        "plan": " > ".join(plan_stages(explain["queryPlanner"]["winningPlan"])),
        "docs": stats["totalDocsExamined"],
        "keys": stats["totalKeysExamined"],
        "returned": stats["nReturned"],
        "ms": stats["executionTimeMillis"],
    }


def main():
    shelter = AnimalShelter(os.environ.get("AAC_USER"), os.environ.get("AAC_PASS"))
    animals = shelter.collection

    # Supports the three rescue filters (equality fields first, range last)
    animals.create_index(
        [("animal_type", 1), ("sex_upon_outcome", 1), ("breed", 1), ("age_upon_outcome_in_weeks", 1)],
        name="rescue_filter",
    )
    # The database itself now refuses a duplicate record number
    animals.create_index("rec_num", unique=True, name="rec_num_unique")
    # animal_id repeats when an animal has more than one outcome, so the unique key is the outcome event: one animal at one point in time
    animals.create_index([("animal_id", 1), ("datetime", 1)], unique=True, name="animal_outcome_unique")

    print("Indexes:", ", ".join(ix["name"] for ix in animals.list_indexes()))
    print()
    print(f"{'Rescue':<10}{'Run':<8}{'Plan':<18}{'Docs examined':>15}{'Keys examined':>15}{'Returned':>10}{'ms':>6}")
    for name, query in RESCUE_QUERIES.items():
        for label, force in (("before", True), ("after", False)):
            r = measure(animals, query, force_scan=force)
            print(f"{name:<10}{label:<8}{r['plan']:<18}{r['docs']:>15}{r['keys']:>15}{r['returned']:>10}{r['ms']:>6}")


if __name__ == "__main__":
    main()