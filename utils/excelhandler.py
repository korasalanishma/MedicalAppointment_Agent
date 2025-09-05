import pandas as pd
import os
from datetime import datetime
from pymongo import MongoClient

def store_appointment_in_database(appointment_data):
    """Store appointment in single MongoDB appointments collection"""
    
    try:
        client = MongoClient("mongodb://localhost:27017/")
        db = client["medical_scheduling"]
        
        # Insert into single appointments collection
        result = db.appointments.insert_one(appointment_data)
        print(f"Appointment stored in appointments collection with ID: {result.inserted_id}")
        return True
        
    except Exception as e:
        print(f"Database storage error: {e}")
        return False

def append_appointment_to_excel(appointment_data):
    """Append new appointment to single Excel file"""
    
    try:
        # Create Output directory if it doesn't exist
        os.makedirs('Output', exist_ok=True)
        
        # Single Excel file name
        excel_filename = "all_appointments.xlsx"
        filepath = os.path.join('Output', excel_filename)
        
        # Convert new appointment to DataFrame
        new_df = pd.DataFrame([appointment_data])
        
        # Check if file already exists
        if os.path.exists(filepath):
            # Read existing file
            existing_df = pd.read_excel(filepath, sheet_name='All Appointments')
            # Append new appointment
            combined_df = pd.concat([existing_df, new_df], ignore_index=True)
        else:
            # First appointment - create new file
            combined_df = new_df
        
        # Save updated file
        with pd.ExcelWriter(filepath, engine='openpyxl') as writer:
            combined_df.to_excel(writer, index=False, sheet_name='All Appointments')
            
            # Auto-adjust column widths
            workbook = writer.book
            worksheet = writer.sheets['All Appointments']
            
            for column in worksheet.columns:
                max_length = 0
                column_letter = column[0].column_letter
                for cell in column:
                    try:
                        if len(str(cell.value)) > max_length:
                            max_length = len(str(cell.value))
                    except:
                        pass
                adjusted_width = min(max_length + 2, 50)
                worksheet.column_dimensions[column_letter].width = adjusted_width
        
        print(f"Appointment appended to: {filepath}")
        return True
        
    except Exception as e:
        print(f"Excel append error: {e}")
        return False

def get_appointment_count():
    """Get total number of appointments in database"""
    
    try:
        client = MongoClient("mongodb://localhost:27017/")
        db = client["medical_scheduling"]
        
        count = db.appointments.count_documents({})
        return count
        
    except Exception as e:
        print(f"Count error: {e}")
        return 0

def get_all_appointments_from_db():
    """Get all appointments from database"""
    
    try:
        client = MongoClient("mongodb://localhost:27017/")
        db = client["medical_scheduling"]
        
        appointments = list(db.appointments.find({}))
        return appointments
        
    except Exception as e:
        print(f"Query error: {e}")
        return []

def get_appointments_by_doctor(doctor_name):
    """Get all appointments for a specific doctor from single collection"""
    
    try:
        client = MongoClient("mongodb://localhost:27017/")
        db = client["medical_scheduling"]
        
        appointments = list(db.appointments.find({"preferred_doctor": doctor_name}))
        return appointments
        
    except Exception as e:
        print(f"Doctor appointments query error: {e}")
        return []