import pandas as pd
from datetime import datetime, timedelta, time
import openpyxl

def create_doctor_schedules():
    # Define doctors
    doctors = [
        {'name': 'Dr. Smith', 'specialty': 'Cardiology'},
        {'name': 'Dr. Johnson', 'specialty': 'General Practice'},
        {'name': 'Dr. Williams', 'specialty': 'Dermatology'}
    ]
    
    # Create schedule for next 10 days only
    schedules = []
    start_date = datetime.now()
    
    for doctor in doctors:
        for day_offset in range(5):  # Next 5 days only
            current_date = start_date + timedelta(days=day_offset)
            
            # Skip weekends
            if current_date.weekday() >= 5:  # Saturday = 5, Sunday = 6
                continue
            
            # Only 3 time slots per day
            time_slots = ['10:00 AM', '02:00 PM', '04:00 PM']
            
            for slot_time in time_slots:
                # Mark some slots as booked (randomly)
                import random
                is_available = random.choice([True, True, False])  # 66% available
                
                schedule_entry = {
                    'doctor': doctor['name'],
                    'specialty': doctor['specialty'],
                    'date': current_date.strftime('%m/%d/%Y'),
                    'time': slot_time,
                    'available': 'Yes' if is_available else 'No'
                }
                
                schedules.append(schedule_entry)
    
    return pd.DataFrame(schedules)

# Create and save doctor schedules
if __name__ == "__main__":
    schedules_df = create_doctor_schedules()
    
    # Save to Excel
    with pd.ExcelWriter('doctors_schedule.xlsx', engine='openpyxl') as writer:
        schedules_df.to_excel(writer, sheet_name='All_Schedules', index=False)
        
        # Create separate sheets for each doctor
        for doctor in schedules_df['doctor'].unique():
            doctor_schedule = schedules_df[schedules_df['doctor'] == doctor]
            sheet_name = doctor.replace('Dr. ', '').replace(' ', '_')
            doctor_schedule.to_excel(writer, sheet_name=sheet_name, index=False)
    
    print("Created doctors_schedule.xlsx!")
    print(f"Total slots created: {len(schedules_df)}")
    print(f"Available slots: {len(schedules_df[schedules_df['available'] == True])}")
    print(schedules_df.head())