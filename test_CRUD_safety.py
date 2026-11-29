import os
import unittest
from CRUD_Python_Module import AnimalShelter


class TestCrudSafety(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.shelter = AnimalShelter(os.environ.get("AAC_USER"), os.environ.get("AAC_PASS"))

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
        ids = ["TEST_COUNTER_A", "TEST_COUNTER_B"]
        try:
            self.assertTrue(self.shelter.create([{"animal_id": i} for i in ids]))
            a, b = (self.shelter.read({"animal_id": i})[0]["rec_num"] for i in ids)
            self.assertGreater(a, 10000)
            self.assertEqual(b, a + 1)
        finally:
            self.shelter.delete({"animal_id": {"$in": ids}})


if __name__ == "__main__":
    unittest.main()