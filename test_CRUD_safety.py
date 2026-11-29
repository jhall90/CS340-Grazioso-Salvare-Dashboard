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


if __name__ == "__main__":
    unittest.main()