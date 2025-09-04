import pymongo
import os
from dotenv import load_dotenv
import logging

# Load environment variables
load_dotenv()

# Configure logging
logger = logging.getLogger(__name__)

def get_database():
    """
    Get MongoDB database connection
    Returns the database object for medical_scheduling database
    """
    try:
        # MongoDB connection string - modify as needed
        connection_string = os.getenv('MONGODB_CONNECTION_STRING', 'mongodb://localhost:27017/')
        
        # Create MongoDB client
        client = pymongo.MongoClient(connection_string)
        
        # Connect to the medical_scheduling database
        db = client["medical_scheduling"]
        
        # Test the connection
        db.list_collection_names()
        
        logger.info("Successfully connected to MongoDB")
        return db
        
    except pymongo.errors.ConnectionFailure as e:
        logger.error(f"Failed to connect to MongoDB: {e}")
        raise Exception(f"Database connection failed: {e}")
    except Exception as e:
        logger.error(f"Unexpected error connecting to database: {e}")
        raise Exception(f"Database connection error: {e}")

def get_collection(collection_name):
    """
    Get a specific collection from the database
    
    Args:
        collection_name (str): Name of the collection to retrieve
        
    Returns:
        pymongo.collection.Collection: The requested collection
    """
    try:
        db = get_database()
        return db[collection_name]
    except Exception as e:
        logger.error(f"Error getting collection {collection_name}: {e}")
        raise

def test_connection():
    """
    Test the database connection and show available collections
    """
    try:
        db = get_database()
        collections = db.list_collection_names()
        print(f"Connected to database. Available collections: {collections}")
        
        # Show sample data from each collection
        for collection_name in collections:
            collection = db[collection_name]
            count = collection.count_documents({})
            sample = collection.find_one()
            print(f"\n{collection_name}: {count} documents")
            if sample:
                print(f"Sample document: {sample}")
        
        return True
    except Exception as e:
        print(f"Connection test failed: {e}")
        return False

if __name__ == "__main__":
    # Test the connection when running this file directly
    test_connection()