import pandas as pd
import random
from datetime import datetime, timedelta

# Create fake patient data
def create_patient_database():
    first_names = ['John', 'Jane', 'Michael', 'Sarah', 'David', 'Lisa', 'Robert', 'Emily', 'James', 'Jessica',
                   'William', 'Ashley', 'Richard', 'Amanda', 'Joseph', 'Melissa', 'Thomas', 'Deborah', 'Christopher', 'Dorothy',
                   'Charles', 'Amy', 'Daniel', 'Angela', 'Matthew', 'Helen', 'Anthony', 'Brenda', 'Mark', 'Emma',
                   'Donald', 'Olivia', 'Steven', 'Kathleen', 'Paul', 'Ruth', 'Andrew', 'Sharon', 'Joshua', 'Michelle',
                   'Kenneth', 'Laura', 'Kevin', 'Sarah', 'Brian', 'Kimberly', 'George', 'Donna', 'Edward', 'Carol']
    
    last_names = ['Smith', 'Johnson', 'Williams', 'Brown', 'Jones', 'Garcia', 'Miller', 'Davis', 'Rodriguez', 'Martinez',
                  'Hernandez', 'Lopez', 'Gonzalez', 'Wilson', 'Anderson', 'Thomas', 'Taylor', 'Moore', 'Jackson', 'Martin',
                  'Lee', 'Perez', 'Thompson', 'White', 'Harris', 'Sanchez', 'Clark', 'Ramirez', 'Lewis', 'Robinson',
                  'Walker', 'Young', 'Allen', 'King', 'Wright', 'Scott', 'Torres', 'Nguyen', 'Hill', 'Flores',
                  'Green', 'Adams', 'Nelson', 'Baker', 'Hall', 'Rivera', 'Campbell', 'Mitchell', 'Carter', 'Roberts']
    
    patients = []
    
    for i in range(50):
        # Generate random patient data
        first_name = random.choice(first_names)
        last_name = random.choice(last_names)
        
        # Random DOB (18-80 years old)
        birth_year = random.randint(1944, 2006)
        birth_month = random.randint(1, 12)
        birth_day = random.randint(1, 28)  # Safe day range
        dob = f"{birth_month:02d}/{birth_day:02d}/{birth_year}"
        
        # Random phone number
        phone = f"({random.randint(200,999)}) {random.randint(200,999)}-{random.randint(1000,9999)}"
        
        # Random email
        email = f"{first_name.lower()}.{last_name.lower()}@email.com"
        
        # Insurance info
        insurance_companies = ['BlueCross BlueShield', 'Aetna', 'Cigna', 'UnitedHealth', 'Humana', 'Kaiser Permanente']
        insurance = random.choice(insurance_companies)
        member_id = f"{random.randint(100000000, 999999999)}"
        
        # Patient type (new vs returning)
        is_returning = random.choice([True, False])
        last_visit = None
        if is_returning:
            # Random last visit date (within past 2 years)
            days_ago = random.randint(30, 730)
            last_visit = (datetime.now() - timedelta(days=days_ago)).strftime("%m/%d/%Y")
        
        patient = {
            'patient_id': f"P{i+1:03d}",
            'first_name': first_name,
            'last_name': last_name,
            'full_name': f"{first_name} {last_name}",
            'date_of_birth': dob,
            'phone': phone,
            'email': email,
            'insurance_company': insurance,
            'member_id': member_id,
            'is_returning_patient': is_returning,
            'last_visit_date': last_visit
        }
        
        patients.append(patient)
    
    return pd.DataFrame(patients)

# Create and save the patient database
if __name__ == "__main__":
    patients_df = create_patient_database()
    patients_df.to_csv('patients.csv', index=False)
    print("Created patients.csv with 50 patients!")
    print(patients_df.head())