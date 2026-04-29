import time
from typing import List, Dict, Any, Generator, Optional

from pymongo import MongoClient
from bson import ObjectId

from config import Config


# ----------------------------
# MongoDB Batch Reader
# ----------------------------
class MongoBatchReader:
    def __init__(self):
        self._validate_config()
        self._connect()

    # ----------------------------
    # Setup
    # ----------------------------
    def _validate_config(self) -> None:
        if not Config.MONGODB_URI:
            raise RuntimeError("MONGODB_URI is missing in .env")

    def _connect(self) -> None:
        self.client = MongoClient(Config.MONGODB_URI)
        self.db = self.client[Config.MONGODB_DB_NAME]
        self.collection = self.db[Config.MONGODB_COLLECTION]

    # ----------------------------
    # Public APIs
    # ----------------------------
    def fetch_batches_by_ids(self, batch_ids: List[str]) -> List[Dict[str, Any]]:
        if not batch_ids:
            return []

        cursor = (
            self.collection
            .find({"batch_id": {"$in": batch_ids}})
            .sort("_id", 1)
        )

        return [self._format_document(doc) for doc in cursor]

    def iterate_batches(
        self,
        start_after_id: Optional[str] = None,
        wait_for_new: bool = True,
        poll_interval: int = 5,
    ) -> Generator[Dict[str, Any], None, None]:
        last_id = start_after_id

        while True:
            cursor = self._get_cursor_after_id(last_id)

            found_new_data = False

            for document in cursor:
                found_new_data = True
                last_id = str(document["_id"])
                yield self._format_document(document)

            if not wait_for_new:
                break

            if not found_new_data:
                time.sleep(poll_interval)

    # ----------------------------
    # Internal helpers
    # ----------------------------
    def _get_cursor_after_id(self, last_id: Optional[str]):
        query = {}

        if last_id:
            try:
                query["_id"] = {"$gt": ObjectId(last_id)}
            except Exception:
                raise ValueError(f"Invalid ObjectId: {last_id}")

        return self.collection.find(query).sort("_id", 1)

    def _format_document(self, document: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "mongo_id": str(document["_id"]),
            "batch_id": document.get("batch_id"),
            "records": document.get("records", []),
            "stored_at": document.get("stored_at"),
        }


# ----------------------------
# Example usage
# ----------------------------
def main():
    reader = MongoBatchReader()

    for batch in reader.iterate_batches():
        print(f"Mongo ID: {batch['mongo_id']} | Batch ID: {batch['batch_id']}")


if __name__ == "__main__":
    main()