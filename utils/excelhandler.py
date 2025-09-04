# utils/excel_handler.py
import pandas as pd
import os
from datetime import datetime

class ExcelHandler:
    def __init__(self):
        self.reports_folder = "reports/"
        # Create reports folder if it doesn't exist
        if not os.path.exists(self.reports_folder):
            os.makedirs(self.reports_folder)
    
    def create_appointment_report(self, appointment_data):
        """Create Excel report for a single appointment"""
        try:
            # Generate filename with timestamp
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"appointment_report_{timestamp}.xlsx"
            filepath = os.path.join(self.reports_folder, filename)
            
            # Convert single appointment to DataFrame
            df = pd.DataFrame([appointment_data])
            
            # Save to Excel
            df.to_excel(filepath, index=False, sheet_name='Appointment_Details')
            
            print(f"Excel report created: {filepath}")
            return filename
            
        except Exception as e:
            print(f"Error creating Excel report: {e}")
            return None
    
    def update_doctor_schedule(self, doctor_name, appointment_date, appointment_time):
        """Update doctor's schedule Excel file"""
        try:
            schedule_file = "doctors_schedule.xlsx"
            
            # Read existing schedule or create new one
            if os.path.exists(schedule_file):
                df = pd.read_excel(schedule_file)
            else:
                df = pd.DataFrame(columns=['Doctor', 'Date', 'Time', 'Status', 'Patient'])
            
            # Add new appointment
            new_entry = {
                'Doctor': doctor_name,
                'Date': appointment_date,
                'Time': appointment_time,
                'Status': 'Booked',
                'Patient': 'Scheduled',
                'Updated_At': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            }
            
            new_row = pd.DataFrame([new_entry])
            df = pd.concat([df, new_row], ignore_index=True)
            
            # Save updated schedule
            df.to_excel(schedule_file, index=False)
            
            return True
            
        except Exception as e:
            print(f"Error updating doctor schedule: {e}")
            return False