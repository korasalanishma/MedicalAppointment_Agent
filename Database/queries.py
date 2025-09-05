from Database.connection import get_database

def search_patient(name, dob=None):
    """Search for patient in database"""
    try:
        db = get_database()
        if not db:
            print("Database connection failed")
            return None
            
        patients = db.patients
        
        # Build search query
        query = {"full_name": {"$regex": name, "$options": "i"}}
        
        # Add DOB filter if provided
        if dob:
            query["date_of_birth"] = dob
        
        print(f"Searching with query: {query}")
        patient = patients.find_one(query)
        print(f"Search result: {patient}")
        
        return patient
        
    except Exception as e:
        print(f"Patient search failed: {e}")
        return None