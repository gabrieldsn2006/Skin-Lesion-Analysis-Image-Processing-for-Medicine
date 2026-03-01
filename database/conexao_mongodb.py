from pymongo import MongoClient
from bson import ObjectId

class conexao_mongodb():
    def __init__(self, uri:str="mongodb://localhost:27017/", database:str="pdi"):
        self.client = MongoClient(uri)
        self.db = self.client[database]

    def get_collection(self, collection_name:str):
        return self.db[collection_name]

    def insert_document(self, collection_name:str, document:dict):
        collection = self.get_collection(collection_name)
        result = collection.insert_one(document)
        return result.inserted_id
    
    def get_document_by_id(self, collection_name:str, document_id:str):
        collection = self.get_collection(collection_name)
        return collection.find_one({"_id": ObjectId(document_id)})

    def find_documents(self, collection_name:str, query:dict):
        collection = self.get_collection(collection_name)
        return list(collection.find(query))

    def close(self):
        self.client.close()

class mongo_db(conexao_mongodb):
    def __init__(self, uri:str, database:str="pdi"):
        super().__init__(uri, database)
    
    
