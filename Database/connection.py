from pymongo import MongoClient

def get_database():
    try:
        # Direct connection without caching
        client = MongoClient("mongodb://localhost:27017/")
        db = client["medical_scheduling"]
        
        # Simple test - just try to access a collection
        db.patients.find_one()
        
        return db
    except:
        return None