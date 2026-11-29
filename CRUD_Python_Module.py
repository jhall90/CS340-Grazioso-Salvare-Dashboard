# Example Python Code to Insert a Document 

from pymongo import MongoClient, ReturnDocument, ASCENDING, DESCENDING
from bson.objectid import ObjectId 

class AnimalShelter(object): 
    """ CRUD operations for Animal collection in MongoDB """ 

    def __init__(self,username,password): 
        # Initializing the MongoClient. This helps to access the MongoDB 
        # databases and collections. This is hard-wired to use the aac 
        # database, the animals collection, and the aac user. 
        # 
        # Credentials are passed in by the caller instead of being hard-coded here.
        # 
        # Connection Variables 
        USER = username 
        PASS = password
        HOST = 'localhost' 
        PORT = 27017 
        DB = 'aac' 
        COL = 'animals' 
        # 
        # Initialize Connection 
        # 
        self.client = MongoClient('mongodb://%s:%s@%s:%d' % (USER,PASS,HOST,PORT)) 
        self.database = self.client['%s' % (DB)] 
        self.collection = self.database['%s' % (COL)] 

    # Reserve the next record number(s) from the counters collection.
    # $inc runs as a single atomic operation on the server, so two inserts at the same time can never be handed the same number, 
    # and there is no longer a sort of the whole collection on every insert.
    def next_record_number(self, count=1):
        counter = self.database.counters.find_one_and_update(
            {"_id": "animals"},
            {"$inc": {"seq": count}},
            upsert=True,
            return_document=ReturnDocument.AFTER,
        )
        if counter is None:
            raise RuntimeError("Could not reserve a record number from the counters collection")
        # Return the first number in the block that was just reserved
        return counter["seq"] - count + 1
            
    # Create method to implement the C in CRUD.
    def create(self, data):
        if data is None:
            raise ValueError("Nothing to save, because data parameter is empty")

        if isinstance(data, dict):
            documents = [data]
        elif isinstance(data, list) and len(data) > 0 and all(isinstance(d, dict) for d in data):
            documents = data
        else:
            raise TypeError("Data must be a dictionary or a non-empty list of dictionaries.")

        try:
            # One counter call reserves a number for every document
            first = self.next_record_number(len(documents))
            for offset, document in enumerate(documents):
                document["rec_num"] = first + offset

            result = self.database.animals.insert_many(documents)
            return len(result.inserted_ids) == len(documents)
        except Exception as e:
            print("Error inserting document:", e)
            return False


    # Create method to implement the R in CRUD.
    def read(self, query):
        if query is not None: 
            try:
                # Use .find() to return all matches
                documents = self.database.animals.find(query)  
                return list(documents) # Convert to list 
            except Exception as e:
                print("Error reading document: ", e)
                return []
        else: 
            raise Exception("Nothing to read, because query parameter is empty")

    # Update method to implement the U in CRUD.
    # An empty query matches every document, so it is refused unless the caller passes confirm_all=True on purpose.
    def update(self, query, new_values, confirm_all=False):
        if query is None or new_values is None:
            raise ValueError("query and new_values are both required")
        if not isinstance(query, dict) or not isinstance(new_values, dict):
            raise TypeError("query and new_values must be dictionaries")
        if len(query) == 0 and not confirm_all:
            raise ValueError("Refusing to update every document without confirm_all=True")
        # update_many needs operators like $set; a plain dict would be rejected or misused
        if len(new_values) == 0 or not all(key.startswith("$") for key in new_values):
            raise ValueError("new_values must use update operators such as $set")

        try:
            result = self.database.animals.update_many(query, new_values)
            return result.modified_count
        except Exception as e:
            print("Error updating document:", e)
            return 0
    
    # Delete method to implement the D in CRUD.
    # Same guard as update: an empty query would delete the whole collection.
    def delete(self, query, confirm_all=False):
        if query is None:
            raise ValueError("query is required")
        if not isinstance(query, dict):
            raise TypeError("query must be a dictionary")
        if len(query) == 0 and not confirm_all:
            raise ValueError("Refusing to delete every document without confirm_all=True")

        try:
            result = self.database.animals.delete_many(query)
            return result.deleted_count
        except Exception as e:
            print("Error deleting document:", e)
            return 0

    # Return every rescue profile in display order, used to build the dashboard's filter options
    def get_rescue_profiles(self):
        return list(self.database.rescue_profiles.find().sort("order", 1))

    # Build the MongoDB query for a rescue type from its profile document, or {} (all animals) when no profile has that name, such as "reset"
    def build_rescue_query(self, rescue_type):
        profile = self.database.rescue_profiles.find_one({"_id": rescue_type})
        if profile is None:
            return {}
        return {
            "animal_type": profile["animal_type"],
            "breed": {"$in": profile["breeds"]},
            "sex_upon_outcome": profile["sex"],
            "age_upon_outcome_in_weeks": {"$gte": profile["min_weeks"], "$lte": profile["max_weeks"]},
        }

    # Count the documents that match a query, used for the table's page count and the pie chart's remainder
    def count(self, query):
        return self.database.animals.count_documents(query)

    # Return one sorted page of results without _id, so only page_size documents leave the database
    def read_page(self, query, page, page_size, sort_field=None, ascending=True):
        if page < 0 or page_size < 1:
            raise ValueError("page must be 0 or more and page_size must be at least 1")
        cursor = self.database.animals.find(query, {"_id": 0})
        # rec_num is unique, so adding it as a tie-breaker keeps rows from repeating or disappearing between pages
        if sort_field:
            cursor = cursor.sort([(sort_field, ASCENDING if ascending else DESCENDING), ("rec_num", ASCENDING)])
        else:
            cursor = cursor.sort("rec_num", ASCENDING)
        return list(cursor.skip(page * page_size).limit(page_size))

    # Count animals per breed on the server with an aggregation pipeline, largest groups first
    def breed_distribution(self, query, limit=15):
        pipeline = [
            {"$match": query},
            {"$group": {"_id": "$breed", "count": {"$sum": 1}}},
            {"$sort": {"count": -1, "_id": 1}},
            {"$limit": limit},
        ]
        return list(self.database.animals.aggregate(pipeline))