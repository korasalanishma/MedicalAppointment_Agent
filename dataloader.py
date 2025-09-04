import pandas as pd
import pymongo
import os
from dotenv import load_dotenv
from datetime import datetime
import logging
from connection import get_database

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()

class DataLoader:
    """
    Data loader class for managing MongoDB data operations
    Since data is already loaded in MongoDB Compass, this provides utilities
    for data refresh, validation, and management
    """
    
    def __init__(self):
        self.db = get_database()
    
    def check_existing_data(self):
        """
        Check what data already exists in the database
        """
        try:
            collections = self.db.list_collection_names()
            logger.info(f"Available collections: {collections}")
            
            for collection_name in collections:
                count = self.db[collection_name].count_documents({})
                logger.info(f"{collection_name}: {count} documents")
                
                # Show sample document
                sample = self.db[collection_name].find_one()
                if sample:
                    logger.info(f"Sample from {collection_name}: {list(sample.keys())}")
            
            return collections
        except Exception as e:
            logger.error(f"Error checking existing data: {e}")
            return []
    
    def load_patients_from_csv(self, csv_file='patients.csv', refresh=False):
        """
        Load patients from CSV file (only if refresh=True or no data exists)
        
        Args:
            csv_file (str): Path to the CSV file
            refresh (bool): Whether to refresh existing data
        """
        try:
            # Check if data already exists
            existing_count = self.db.patients.count_documents({})
            
            if existing_count > 0 and not refresh:
                logger.info(f"Patients collection already has {existing_count} documents. Use refresh=True to reload.")
                return existing_count
            
            if not os.path.exists(csv_file):
                logger.warning(f"CSV file {csv_file} not found. Skipping patient load.")
                return 0
            
            logger.info(f"Loading patients from {csv_file}...")
            patients_df = pd.read_csv(csv_file)
            
            # Clean and prepare data
            patients_df = self._clean_patient_data(patients_df)
            patients = patients_df.to_dict('records')
            
            if refresh:
                self.db.patients.delete_many({})
                logger.info("Cleared existing patient data")
            
            # Insert data
            result = self.db.patients.insert_many(patients)
            logger.info(f"✅ Loaded {len(result.inserted_ids)} patients")
            
            return len(result.inserted_ids)
            
        except Exception as e:
            logger.error(f"Error loading patients: {e}")
            return 0
    
    def load_doctors_from_excel(self, excel_file='doctors_schedule.xlsx', refresh=False):
        """
        Load doctors from Excel file (only if refresh=True or no data exists)
        
        Args:
            excel_file (str): Path to the Excel file
            refresh (bool): Whether to refresh existing data
        """
        try:
            # Check if data already exists
            existing_count = self.db.doctors.count_documents({})
            
            if existing_count > 0 and not refresh:
                logger.info(f"Doctors collection already has {existing_count} documents. Use refresh=True to reload.")
                return existing_count
            
            if not os.path.exists(excel_file):
                logger.warning(f"Excel file {excel_file} not found. Skipping doctor load.")
                return 0
            
            logger.info(f"Loading doctors from {excel_file}...")
            doctors_df = pd.read_excel(excel_file)
            
            # Clean and prepare data
            doctors_df = self._clean_doctor_data(doctors_df)
            doctors = doctors_df.to_dict('records')
            
            if refresh:
                self.db.doctors.delete_many({})
                logger.info("Cleared existing doctor data")
            
            # Insert data
            result = self.db.doctors.insert_many(doctors)
            logger.info(f"✅ Loaded {len(result.inserted_ids)} doctors")
            
            return len(result.inserted_ids)
            
        except Exception as e:
            logger.error(f"Error loading doctors: {e}")
            return 0
    
    def _clean_patient_data(self, df):
        """Clean and validate patient data"""
        # Add any data cleaning logic here
        # For example:
        # - Remove duplicates
        # - Validate phone numbers
        # - Standardize date formats
        # - Handle missing values
        
        # Remove duplicates based on patient_id if exists
        if 'patient_id' in df.columns:
            df = df.drop_duplicates(subset=['patient_id'])
        
        # Add loaded timestamp
        df['loaded_at'] = datetime.now().isoformat()
        
        logger.info(f"Cleaned patient data: {len(df)} records")
        return df
    
    def _clean_doctor_data(self, df):
        """Clean and validate doctor data"""
        # Add any data cleaning logic here
        # For example:
        # - Remove duplicates
        # - Validate schedules
        # - Standardize specialties
        # - Handle missing values
        
        # Remove duplicates based on doctor_id if exists
        if 'doctor_id' in df.columns:
            df = df.drop_duplicates(subset=['doctor_id'])
        
        # Add loaded timestamp
        df['loaded_at'] = datetime.now().isoformat()
        
        logger.info(f"Cleaned doctor data: {len(df)} records")
        return df
    
    def validate_data_integrity(self):
        """
        Validate data integrity in the database using actual field names
        """
        try:
            issues = []
            
            # Check patients collection
            patients_count = self.db.patients.count_documents({})
            if patients_count == 0:
                issues.append("No patients found in database")
            else:
                logger.info(f"patients: {patients_count} documents")
                
                # Get sample patient to check actual field structure
                sample_patient = self.db.patients.find_one()
                if sample_patient:
                    actual_fields = list(sample_patient.keys())
                    logger.info(f"Patient fields: {actual_fields}")
                    
                    # Check for patients with missing full_name (based on your actual data structure)
                    patients_missing_name = self.db.patients.count_documents({
                        "$or": [
                            {"full_name": {"$exists": False}},
                            {"full_name": None},
                            {"full_name": ""}
                        ]
                    })
                    
                    if patients_missing_name > 0:
                        issues.append(f"Patients missing fields: ['full_name'] - {patients_missing_name} records")
            
            # Check doctors collection
            doctors_count = self.db.doctors.count_documents({})
            if doctors_count == 0:
                issues.append("No doctors found in database")
            else:
                logger.info(f"doctors: {doctors_count} documents")
                
                # Get sample doctor to check actual field structure
                sample_doctor = self.db.doctors.find_one()
                if sample_doctor:
                    actual_fields = list(sample_doctor.keys())
                    logger.info(f"Doctor fields: {actual_fields}")
                    
                    # Check for doctors with missing doctor field (based on your actual data structure)
                    doctors_missing_name = self.db.doctors.count_documents({
                        "$or": [
                            {"doctor": {"$exists": False}},
                            {"doctor": None},
                            {"doctor": ""}
                        ]
                    })
                    
                    if doctors_missing_name > 0:
                        issues.append(f"Doctors missing fields: ['doctor'] - {doctors_missing_name} records")
            
            if issues:
                logger.warning(f"❌ Data validation issues found: {issues}")
                return False, issues
            else:
                logger.info("✅ Data validation passed")
                return True, []
                
        except Exception as e:
            logger.error(f"Error validating data integrity: {e}")
            return False, [str(e)]
    
    def get_data_summary(self):
        """
        Get a summary of data in the database
        """
        try:
            summary = {}
            
            print("Data Summary:")
            # Get collection stats
            collections = self.db.list_collection_names()
            for collection_name in collections:
                collection = self.db[collection_name]
                count = collection.count_documents({})
                sample_doc = collection.find_one()
                sample_fields = list(sample_doc.keys()) if sample_doc else []
                
                summary[collection_name] = {
                    'count': count,
                    'sample_fields': sample_fields
                }
                
                print(f"{collection_name}: {count} documents")
                print(f"  Fields: {sample_fields}")
            
            return summary
            
        except Exception as e:
            logger.error(f"Error getting data summary: {e}")
            return {}
    
    def check_field_consistency(self):
        """
        Check field consistency across documents in collections
        """
        try:
            print("\nValidating data integrity...")
            
            # Check patients
            patients = list(self.db.patients.find({}, {"_id": 0}).limit(5))
            if patients:
                print(f"Sample patient fields: {list(patients[0].keys())}")
                
                # Check for missing full_name in patients
                missing_fullname = self.db.patients.count_documents({
                    "$or": [
                        {"full_name": {"$exists": False}},
                        {"full_name": None},
                        {"full_name": ""}
                    ]
                })
                
                if missing_fullname > 0:
                    print(f"⚠️  Patients missing 'full_name': {missing_fullname}")
                else:
                    print("✅ All patients have 'full_name'")
            
            # Check doctors
            doctors = list(self.db.doctors.find({}, {"_id": 0}).limit(5))
            if doctors:
                print(f"Sample doctor fields: {list(doctors[0].keys())}")
                
                # Check for missing doctor name in doctors
                missing_doctor = self.db.doctors.count_documents({
                    "$or": [
                        {"doctor": {"$exists": False}},
                        {"doctor": None},
                        {"doctor": ""}
                    ]
                })
                
                if missing_doctor > 0:
                    print(f"⚠️  Doctors missing 'doctor': {missing_doctor}")
                else:
                    print("✅ All doctors have 'doctor' field")
            
        except Exception as e:
            logger.error(f"Error checking field consistency: {e}")

# Utility functions for backward compatibility
def load_data_if_needed():
    """
    Load data only if collections are empty
    """
    loader = DataLoader()
    loader.check_existing_data()
    
    # Only load if data doesn't exist
    loader.load_patients_from_csv()
    loader.load_doctors_from_excel()
    
    # Validate data
    is_valid, issues = loader.validate_data_integrity()
    if not is_valid:
        logger.warning(f"❌ Data validation issues: {issues}")
    
    return loader.get_data_summary()

if __name__ == "__main__":
    # When run directly, check existing data and optionally load new data
    print("Medical Scheduling Data Loader")
    print("==============================")
    
    loader = DataLoader()
    
    # Check existing data
    print("\nChecking existing data...")
    collections = loader.check_existing_data()
    
    # Get data summary
    print()
    summary = loader.get_data_summary()
    
    # Check field consistency and validate data
    loader.check_field_consistency()
    
    # Full validation
    is_valid, issues = loader.validate_data_integrity()
    
    # Option to refresh data
    print()
    refresh_choice = input("Do you want to refresh data from files? (y/n): ").lower().strip()
    if refresh_choice == 'y':
        print("\nRefreshing data...")
        loader.load_patients_from_csv(refresh=True)
        loader.load_doctors_from_excel(refresh=True)