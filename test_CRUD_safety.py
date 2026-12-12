import os
import unittest
from CRUD_Python_Module import AnimalShelter


def sample_animal(animal_id):
    # A minimal document that satisfies the $jsonSchema validator
    return {
        "animal_id": animal_id,
        "animal_type": "Dog",
        "breed": "Test Breed",
        "sex_upon_outcome": "Intact Male",
        "datetime": "2026-11-29 10:00:00",
        "age_upon_outcome_in_weeks": 52.0,
    }


class TestCrudSafety(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.shelter = AnimalShelter.from_config("app")

    def test_delete_refuses_empty_query(self):
        with self.assertRaises(ValueError):
            self.shelter.delete({})

    def test_update_refuses_empty_query(self):
        with self.assertRaises(ValueError):
            self.shelter.update({}, {"$set": {"color": "Test"}})

    def test_update_requires_operator(self):
        with self.assertRaises(ValueError):
            self.shelter.update({"animal_id": "A000000"}, {"color": "Test"})

    def test_none_and_wrong_types_rejected(self):
        with self.assertRaises(ValueError):
            self.shelter.delete(None)
        with self.assertRaises(TypeError):
            self.shelter.delete("animal_id")

    def test_delete_with_real_query_still_works(self):
        # No animal has this ID, so nothing is removed
        self.assertEqual(self.shelter.delete({"animal_id": "NO_SUCH_ID"}), 0)

    def test_create_assigns_sequential_numbers(self):
        ids = ["A999991", "A999992"]
        try:
            self.assertTrue(self.shelter.create([sample_animal(i) for i in ids]))
            a, b = (self.shelter.read({"animal_id": i})[0]["rec_num"] for i in ids)
            self.assertGreater(a, 10000)
            self.assertEqual(b, a + 1)
        finally:
            self.shelter.delete({"animal_id": {"$in": ids}})
    
    def test_unique_index_rejects_duplicate_outcome(self):
        try:
            self.assertTrue(self.shelter.create(sample_animal("A999996")))
            # Same animal at the same datetime is the same outcome event, so the unique index refuses the second insert
            self.assertFalse(self.shelter.create(sample_animal("A999996")))
            self.assertEqual(len(self.shelter.read({"animal_id": "A999996"})), 1)
        finally:
            self.shelter.delete({"animal_id": "A999996"})

    def test_validator_rejects_invalid_value(self):
        bad = sample_animal("A999993")
        bad["animal_type"] = "Dinosaur"
        try:
            self.assertFalse(self.shelter.create(bad))
            self.assertEqual(self.shelter.read({"animal_id": "A999993"}), [])
        finally:
            self.shelter.delete({"animal_id": "A999993"})

    def test_validator_rejects_missing_required_field(self):
        bad = sample_animal("A999994")
        del bad["breed"]
        try:
            self.assertFalse(self.shelter.create(bad))
            self.assertEqual(self.shelter.read({"animal_id": "A999994"}), [])
        finally:
            self.shelter.delete({"animal_id": "A999994"})

    def test_rescue_query_built_from_profile(self):
        query = self.shelter.build_rescue_query("water")
        self.assertEqual(query["sex_upon_outcome"], "Intact Female")
        # Same 17 results as the original hard-coded water filter
        self.assertEqual(len(self.shelter.read(query)), 17)

    def test_reset_returns_empty_query(self):
        self.assertEqual(self.shelter.build_rescue_query("reset"), {})

    def test_read_page_returns_one_page(self):
        query = self.shelter.build_rescue_query("water")
        first = self.shelter.read_page(query, 0, 10)
        second = self.shelter.read_page(query, 1, 10)
        self.assertEqual(len(first), 10)
        self.assertEqual(len(second), 7)
        self.assertNotIn("_id", first[0])
        # No animal appears on both pages
        self.assertFalse({d["rec_num"] for d in first} & {d["rec_num"] for d in second})

    def test_breed_distribution_matches_count(self):
        query = self.shelter.build_rescue_query("water")
        breeds = self.shelter.breed_distribution(query, limit=100)
        self.assertEqual(sum(b["count"] for b in breeds), self.shelter.count(query))

    @unittest.skipUnless(os.environ.get("AAC_READER_PASS"), "set AAC_READER_PASS to test the read-only user")
    def test_reader_cannot_write(self):
        reader = AnimalShelter.from_config("dashboard")
        try:
            # The dashboard user can read
            self.assertEqual(len(reader.read_page({}, 0, 1)), 1)
            # but MongoDB refuses its writes
            self.assertFalse(reader.create(sample_animal("A999995")))
            self.assertEqual(self.shelter.read({"animal_id": "A999995"}), [])
        finally:
            self.shelter.delete({"animal_id": "A999995"})

if __name__ == "__main__":
    unittest.main()