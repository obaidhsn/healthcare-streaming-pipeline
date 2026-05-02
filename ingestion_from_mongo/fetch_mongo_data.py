from pymongo import MongoClient
from bson import ObjectId
import time

from config import Config


class MongoBatchReader:
    def __init__(self):
        if not Config.MONGODB_URI:
            raise RuntimeError("MONGODB_URI is missing in .env")

        self.client = MongoClient(Config.MONGODB_URI)
        self.db = self.client[Config.MONGODB_DB_NAME]
        self.collection = self.db[Config.MONGODB_COLLECTION]

    def get_all_batch_ids(self) -> set:
        """Return all distinct batch_ids in the raw collection."""
        return {
            str(doc.get("batch_id"))
            for doc in self.collection.find({"batch_id": {"$exists": True}}, {"batch_id": 1})
            if doc.get("batch_id")
        }

    def fetch_batches_by_ids(self, batch_ids):
        cursor = self.collection.find(
            {"batch_id": {"$in": batch_ids}}
        ).sort("_id", 1)

        batches = []

        for document in cursor:
            batches.append(
                {
                    "mongo_id": str(document["_id"]),
                    "batch_id": document.get("batch_id"),
                    "records": document.get("records", []),
                    "stored_at": document.get("stored_at"),
                }
            )

        return batches

    def iterate_batches(self, start_after_id=None, wait_for_new=True, poll_interval=5):
        last_id = start_after_id

        while True:
            query = {}

            if last_id:
                query["_id"] = {"$gt": ObjectId(last_id)}

            cursor = self.collection.find(query).sort("_id", 1)
            found_new_data = False

            for document in cursor:
                found_new_data = True
                last_id = str(document["_id"])

                yield {
                    "mongo_id": last_id,
                    "batch_id": document.get("batch_id"),
                    "records": document.get("records", []),
                    "stored_at": document.get("stored_at"),
                }

            if not wait_for_new:
                break

            if not found_new_data:
                time.sleep(poll_interval)


if __name__ == "__main__":
    reader = MongoBatchReader()

    for batch in reader.iterate_batches():
        print(f"Mongo ID: {batch['mongo_id']} | Batch ID: {batch['batch_id']}")
