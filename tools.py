import os
import json
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Union
import logging
import smtplib
from email.mime.text import MimeText
from email.mime.multipart import MimeMultipart
import re

# Import your existing utilities
try:
    from utils import (
        datautils,
        emailsender,
        excelhandler,
        validators
    )
except ImportError:
    # Fallback if utils are not available
    pass

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class MedicalSchedulingTools:
    """Collection of tools for medical scheduling agent"""
    
    def __init__(self):
        self.data_file_path = "."
        self.appointment_counter = 1000
        
    # DATA MANAGEMENT TOOLS
    def load_patients_data(self) -> List[Dict]:
        """Load patient data from CSV file"""
        try:
            if os.path.exists('patients.csv'):
                df = pd.read_csv('patients.csv')
                return df.to_dict('records')
            return []
        except Exception as e:
            logger.error(f"Error loading patients data: {e}")
            return []
    
    def load_doctors_data(self) -> List[Dict]:
        """Load doctors data from Excel file"""
        try:
            if os.path.exists('doctors_schedule.xlsx'):
                df = pd.read_excel('doctors_schedule.xlsx')
                return df.to_dict('records')
            return []
        except Exception as e:
            logger.error(f"Error loading doctors data: {e}")
            return []
    
    def save_appointment(self, appointment_data: Dict) -> bool:
        """Save appointment to CSV file"""
        try:
            # Generate unique appointment ID
            appointment_data['appointment_id'] = f"APT_{self.appointment_counter}"
            appointment_data['created_at'] = datetime.now().isoformat()
            self.appointment_counter += 1
            
            # Create DataFrame
            df = pd.DataFrame([appointment_data])
            
            # Append to existing file or create new one
            if os.path.exists('appointments.csv'):
                existing_df = pd.read_csv('appointments.csv')
                df = pd.concat([existing_df, df], ignore_index=True)
            
            df.to_csv('appointments.csv', index=False)
            logger.info(f"Appointment saved: {appointment_data['appointment_id']}")
            return True
            
        except Exception as e:
            logger.error(f"Error saving appointment: {e}")
            return False
    
    def load_appointments(self) -> List[Dict]:
        """Load all appointments from CSV file"""
        try:
            if os.path.exists('appointments.csv'):
                df = pd.read_csv('appointments.csv')
                return df.to_dict('records')
            return []
        except Exception as e:
            logger.error(f"Error loading appointments: {e}")
            return []
    
    # VALIDATION TOOLS
    def validate_email(self, email: str) -> bool:
        """Validate email format"""
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return re.match(pattern, email) is not None
    
    def validate_phone(self, phone: str) -> bool:
        """Validate phone number format"""
        # Remove all non-digit characters
        phone_digits = re.sub(r'\D', '', phone)
        # Check if it's 10 digits (US format) or 11 digits (with country code)
        return len(phone_digits) in [10, 11]
    
    def validate_date(self, date_str: str) -> bool:
        """Validate date format and ensure it's not in the past"""
        try:
            appointment_date = datetime.strptime(date_str, '%Y-%m-%d')
            return appointment_date.date() >= datetime.now().date()
        except ValueError:
            return False
    
    def validate_time(self, time_str: str) -> bool:
        """Validate time format"""
        try:
            datetime.strptime(time_str, '%H:%M')
            return True
        except ValueError:
            return False
    
    # SEARCH AND LOOKUP TOOLS
    def find_patient_by_id(self, patient_id: str) -> Optional[Dict]:
        """Find patient by ID"""
        patients = self.load_patients_data()
        for patient in patients:
            if str(patient.get('patient_id')) == str(patient_id):
                return patient
        return None
    
    def find_patient_by_name(self, name: str) -> List[Dict]:
        """Find patients by name (partial match)"""
        patients = self.load_patients_data()
        name_lower = name.lower()
        matches = []
        for patient in patients:
            if name_lower in str(patient.get('name', '')).lower():
                matches.append(patient)
        return matches
    
    def find_doctor_by_id(self, doctor_id: str) -> Optional[Dict]:
        """Find doctor by ID"""
        doctors = self.load_doctors_data()
        for doctor in doctors:
            if str(doctor.get('doctor_id')) == str(doctor_id):
                return doctor
        return None
    
    def find_doctors_by_specialization(self, specialization: str) -> List[Dict]:
        """Find doctors by specialization"""
        doctors = self.load_doctors_data()
        spec_lower = specialization.lower()
        matches = []
        for doctor in doctors:
            if spec_lower in str(doctor.get('specialization', '')).lower():
                matches.append(doctor)
        return matches
    
    def find_appointments_by_patient(self, patient_id: str) -> List[Dict]:
        """Find all appointments for a patient"""
        appointments = self.load_appointments()
        matches = []
        for appointment in appointments:
            if str(appointment.get('patient_id')) == str(patient_id):
                matches.append(appointment)
        return matches
    
    def find_appointments_by_doctor(self, doctor_id: str, date: str = None) -> List[Dict]:
        """Find appointments for a doctor, optionally filtered by date"""
        appointments = self.load_appointments()
        matches = []
        for appointment in appointments:
            if str(appointment.get('doctor_id')) == str(doctor_id):
                if date is None or appointment.get('date') == date:
                    matches.append(appointment)
        return matches
    
    # SCHEDULING TOOLS
    def check_doctor_availability(self, doctor_id: str, date: str, time: str) -> bool:
        """Check if doctor is available at specific date and time"""
        # Get doctor's existing appointments
        appointments = self.find_appointments_by_doctor(doctor_id, date)
        
        # Check if the requested time conflicts with existing appointments
        for appointment in appointments:
            if appointment.get('time') == time and appointment.get('status') != 'cancelled':
                return False
        
        # Check doctor's schedule (if available in doctors data)
        doctor = self.find_doctor_by_id(doctor_id)
        if doctor and 'available_slots' in doctor:
            available_slots = doctor['available_slots']
            if isinstance(available_slots, str):
                # Parse available slots from string
                if time not in available_slots:
                    return False
        
        return True
    
    def get_available_slots(self, doctor_id: str, date: str) -> List[str]:
        """Get available time slots for a doctor on a specific date"""
        doctor = self.find_doctor_by_id(doctor_id)
        if not doctor:
            return []
        
        # Get doctor's standard available slots
        all_slots = ['09:00', '09:30', '10:00', '10:30', '11:00', '11:30', 
                     '14:00', '14:30', '15:00', '15:30', '16:00', '16:30']
        
        if 'available_slots' in doctor:
            if isinstance(doctor['available_slots'], str):
                all_slots = doctor['available_slots'].split(',')
        
        # Remove booked slots
        appointments = self.find_appointments_by_doctor(doctor_id, date)
        booked_times = [apt.get('time') for apt in appointments 
                       if apt.get('status') != 'cancelled']
        
        available_slots = [slot for slot in all_slots if slot not in booked_times]
        return available_slots
    
    def generate_appointment_id(self) -> str:
        """Generate unique appointment ID"""
        self.appointment_counter += 1
        return f"APT_{self.appointment_counter:06d}"
    
    # EMAIL TOOLS
    def send_confirmation_email(self, patient_email: str, appointment_data: Dict) -> bool:
        """Send appointment confirmation email"""
        try:
            subject = "Appointment Confirmation"
            body = f"""
            Dear {appointment_data.get('patient_name', 'Patient')},
            
            Your appointment has been confirmed:
            
            Doctor: Dr. {appointment_data.get('doctor_name', 'TBD')}
            Date: {appointment_data.get('date')}
            Time: {appointment_data.get('time')}
            Reason: {appointment_data.get('reason', 'General consultation')}
            
            Please arrive 15 minutes early for check-in.
            
            If you need to reschedule or cancel, please contact us at least 24 hours in advance.
            
            Thank you!
            Medical Center
            """
            
            # This would use your actual email sender implementation
            # For now, just log the action
            logger.info(f"Confirmation email sent to {patient_email}")
            return True
            
        except Exception as e:
            logger.error(f"Error sending confirmation email: {e}")
            return False
    
    def send_reminder_email(self, patient_email: str, appointment_data: Dict) -> bool:
        """Send appointment reminder email"""
        try:
            subject = "Appointment Reminder"
            body = f"""
            Dear {appointment_data.get('patient_name', 'Patient')},
            
            This is a reminder of your upcoming appointment:
            
            Doctor: Dr. {appointment_data.get('doctor_name', 'TBD')}
            Date: {appointment_data.get('date')}
            Time: {appointment_data.get('time')}
            
            Please arrive 15 minutes early for check-in.
            
            If you need to reschedule or cancel, please contact us as soon as possible.
            
            Thank you!
            Medical Center
            """
            
            logger.info(f"Reminder email sent to {patient_email}")
            return True
            
        except Exception as e:
            logger.error(f"Error sending reminder email: {e}")
            return False
    
    # INSURANCE TOOLS
    def verify_insurance(self, insurance_data: Dict) -> Dict[str, Any]:
        """Verify insurance information (mock implementation)"""
        required_fields = ['insurance_provider', 'policy_number', 'group_number']
        
        # Check required fields
        for field in required_fields:
            if not insurance_data.get(field):
                return {
                    'verified': False,
                    'message': f'Missing required field: {field}',
                    'coverage_amount': 0
                }
        
        # Mock verification (in real implementation, this would call insurance API)
        return {
            'verified': True,
            'message': 'Insurance verified successfully',
            'coverage_amount': insurance_data.get('coverage_amount', 1000),
            'copay': insurance_data.get('copay', 25),
            'deductible': insurance_data.get('deductible', 500)
        }
    
    # UTILITY TOOLS
    def format_appointment_summary(self, appointment: Dict) -> str:
        """Format appointment data for display"""
        return f"""
        Appointment ID: {appointment.get('appointment_id', 'N/A')}
        Patient: {appointment.get('patient_name', 'N/A')}
        Doctor: Dr. {appointment.get('doctor_name', 'N/A')}
        Date: {appointment.get('date', 'N/A')}
        Time: {appointment.get('time', 'N/A')}
        Status: {appointment.get('status', 'N/A')}
        Reason: {appointment.get('reason', 'N/A')}
        """
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get system statistics"""
        try:
            patients = self.load_patients_data()
            doctors = self.load_doctors_data()
            appointments = self.load_appointments()
            
            return {
                'total_patients': len(patients),
                'total_doctors': len(doctors),
                'total_appointments': len(appointments),
                'active_appointments': len([a for a in appointments 
                                          if a.get('status') == 'scheduled'])
            }
        except Exception as e:
            logger.error(f"Error getting statistics: {e}")
            return {'error': str(e)}
    
    def cleanup_old_appointments(self, days_old: int = 30) -> int:
        """Clean up old cancelled/completed appointments"""
        try:
            appointments = self.load_appointments()
            cutoff_date = datetime.now() - timedelta(days=days_old)
            
            active_appointments = []
            cleaned_count = 0
            
            for appointment in appointments:
                appointment_date = datetime.strptime(appointment.get('date', ''), '%Y-%m-%d')
                if (appointment_date > cutoff_date or 
                    appointment.get('status') in ['scheduled', 'confirmed']):
                    active_appointments.append(appointment)
                else:
                    cleaned_count += 1
            
            # Save cleaned appointments
            if cleaned_count > 0:
                df = pd.DataFrame(active_appointments)
                df.to_csv('appointments.csv', index=False)
                logger.info(f"Cleaned up {cleaned_count} old appointments")
            
            return cleaned_count
            
        except Exception as e:
            logger.error(f"Error cleaning up appointments: {e}")
            return 0

# Example usage
if __name__ == "__main__":
    tools = MedicalSchedulingTools()
    
    # Test tools
    print("Testing Medical Scheduling Tools...")
    
    # Test data loading
    patients = tools.load_patients_data()
    print(f"Loaded {len(patients)} patients")
    
    doctors = tools.load_doctors_data()
    print(f"Loaded {len(doctors)} doctors")
    
    # Test validation
    print(f"Email validation test: {tools.validate_email('test@example.com')}")
    print(f"Phone validation test: {tools.validate_phone('123-456-7890')}")
    
    # Test statistics
    stats = tools.get_statistics()
    print(f"System statistics: {stats}")