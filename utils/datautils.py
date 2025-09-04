import pandas as pd
from datetime import datetime, timedelta
import logging
import re
from typing import List, Dict, Optional, Tuple
from connection import get_database

logger = logging.getLogger(__name__)

class DataUtils:
    """
    Data utility class for medical scheduling operations
    Handles patient lookup, doctor scheduling, and appointment management
    """
    
    def __init__(self):
        self.db = get_database()
    
    def get_patients(self, limit=None) -> List[Dict]:
        """Get all patients from database"""
        try:
            query = self.db.patients.find()
            if limit:
                query = query.limit(limit)
            return list(query)
        except Exception as e:
            logger.error(f"Error getting patients: {e}")
            return []
    
    def get_doctors(self, limit=None) -> List[Dict]:
        """Get all doctors from database"""
        try:
            query = self.db.doctors.find()
            if limit:
                query = query.limit(limit)
            return list(query)
        except Exception as e:
            logger.error(f"Error getting doctors: {e}")
            return []
    
    def search_patient_by_name_dob(self, full_name: str, date_of_birth: str) -> Optional[Dict]:
        """
        Search for patient by full name and date of birth
        Returns patient data if found, None if new patient
        """
        try:
            # Clean and normalize inputs
            name_clean = full_name.strip().title()
            
            # Search by exact name and DOB match
            patient = self.db.patients.find_one({
                "full_name": {"$regex": re.escape(name_clean), "$options": "i"},
                "date_of_birth": date_of_birth
            })
            
            if patient:
                logger.info(f"Found returning patient: {patient['full_name']}")
                return patient
            else:
                logger.info(f"New patient: {full_name}")
                return None
                
        except Exception as e:
            logger.error(f"Error searching patient: {e}")
            return None
    
    def search_patients(self, search_term: str) -> List[Dict]:
        """Search patients by name, phone, or email"""
        try:
            query = {
                "$or": [
                    {"full_name": {"$regex": search_term, "$options": "i"}},
                    {"phone": {"$regex": search_term, "$options": "i"}},
                    {"email": {"$regex": search_term, "$options": "i"}}
                ]
            }
            return list(self.db.patients.find(query))
        except Exception as e:
            logger.error(f"Error searching patients: {e}")
            return []
    
    def get_patient_by_id(self, patient_id: int) -> Optional[Dict]:
        """Get specific patient by ID"""
        try:
            return self.db.patients.find_one({"patient_id": patient_id})
        except Exception as e:
            logger.error(f"Error getting patient {patient_id}: {e}")
            return None
    
    def is_returning_patient(self, full_name: str, date_of_birth: str) -> Tuple[bool, Optional[Dict]]:
        """
        Check if patient is returning based on name and DOB
        Returns (is_returning, patient_data)
        """
        patient_data = self.search_patient_by_name_dob(full_name, date_of_birth)
        
        if patient_data:
            # Check if they have previous visits
            is_returning = patient_data.get('is_returning_patient', False)
            has_last_visit = patient_data.get('last_visit_date') is not None
            
            return (is_returning or has_last_visit, patient_data)
        
        return (False, None)
    
    def get_available_doctors(self, date: str = None, specialty: str = None, location: str = None) -> List[Dict]:
        """
        Get available doctors filtered by date, specialty, and location
        """
        try:
            query = {"available": "Yes"}
            
            if date:
                query["date"] = date
            if specialty:
                query["specialty"] = {"$regex": specialty, "$options": "i"}
            
            doctors = list(self.db.doctors.find(query))
            logger.info(f"Found {len(doctors)} available doctors")
            return doctors
            
        except Exception as e:
            logger.error(f"Error getting available doctors: {e}")
            return []
    
    def get_doctor_schedule(self, doctor_name: str, date: str = None) -> List[Dict]:
        """Get schedule for specific doctor"""
        try:
            query = {"doctor": {"$regex": re.escape(doctor_name), "$options": "i"}}
            
            if date:
                query["date"] = date
            
            schedule = list(self.db.doctors.find(query))
            return schedule
            
        except Exception as e:
            logger.error(f"Error getting doctor schedule: {e}")
            return []
    
    def get_available_time_slots(self, doctor_name: str, date: str, appointment_duration: int = 30) -> List[str]:
        """
        Get available time slots for a doctor on a specific date
        appointment_duration: 30 min for returning, 60 min for new patients
        """
        try:
            # Get doctor's schedule for the date
            schedule = self.get_doctor_schedule(doctor_name, date)
            
            if not schedule:
                return []
            
            available_slots = []
            for slot in schedule:
                if slot.get('available') == 'Yes':
                    time_slot = slot.get('time')
                    if time_slot:
                        # For simplicity, return the available times
                        # In real implementation, you'd check for conflicts
                        available_slots.append(time_slot)
            
            return available_slots
            
        except Exception as e:
            logger.error(f"Error getting time slots: {e}")
            return []
    
    def validate_insurance_info(self, insurance_company: str, member_id: str, group_number: str = None) -> Dict:
        """
        Validate insurance information
        Returns validation result with status and details
        """
        validation_result = {
            'valid': True,
            'errors': [],
            'warnings': []
        }
        
        # Basic validation rules
        if not insurance_company or len(insurance_company.strip()) < 2:
            validation_result['valid'] = False
            validation_result['errors'].append("Insurance company name is required")
        
        if not member_id or len(member_id.strip()) < 3:
            validation_result['valid'] = False
            validation_result['errors'].append("Member ID is required and must be at least 3 characters")
        
        # Check if insurance company exists in our database
        known_insurers = [
            "BlueCross BlueShield", "Aetna", "Cigna", "UnitedHealthcare", 
            "Anthem", "Humana", "Kaiser Permanente", "Medicare", "Medicaid"
        ]
        
        if insurance_company not in known_insurers:
            validation_result['warnings'].append(f"Insurance company '{insurance_company}' not in our common list")
        
        return validation_result
    
    def create_appointment_record(self, patient_data: Dict, doctor: str, date: str, 
                                time: str, appointment_type: str, duration: int, 
                                insurance_info: Dict) -> Dict:
        """
        Create appointment record structure
        """
        appointment = {
            'appointment_id': f"APT_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            'patient_info': {
                'full_name': patient_data.get('full_name'),
                'date_of_birth': patient_data.get('date_of_birth'),
                'phone': patient_data.get('phone'),
                'email': patient_data.get('email'),
                'patient_id': patient_data.get('patient_id')
            },
            'appointment_details': {
                'doctor': doctor,
                'specialty': self.get_doctor_specialty(doctor),
                'date': date,
                'time': time,
                'duration_minutes': duration,
                'appointment_type': appointment_type,  # 'new_patient' or 'returning_patient'
                'status': 'scheduled'
            },
            'insurance_info': insurance_info,
            'created_at': datetime.now().isoformat(),
            'reminder_status': {
                'reminder_1_sent': False,
                'reminder_2_sent': False,
                'reminder_3_sent': False,
                'forms_filled': False,
                'visit_confirmed': False
            }
        }
        
        return appointment
    
    def get_doctor_specialty(self, doctor_name: str) -> str:
        """Get doctor's specialty"""
        try:
            doctor = self.db.doctors.find_one({"doctor": {"$regex": re.escape(doctor_name), "$options": "i"}})
            return doctor.get('specialty', 'General') if doctor else 'General'
        except Exception as e:
            logger.error(f"Error getting doctor specialty: {e}")
            return 'General'
    
    def save_appointment(self, appointment_data: Dict) -> bool:
        """Save appointment to database"""
        try:
            # Create appointments collection if it doesn't exist
            result = self.db.appointments.insert_one(appointment_data)
            logger.info(f"Appointment saved with ID: {result.inserted_id}")
            return True
        except Exception as e:
            logger.error(f"Error saving appointment: {e}")
            return False
    
    def get_appointments(self, patient_name: str = None, doctor: str = None, date: str = None) -> List[Dict]:
        """Get appointments with optional filters"""
        try:
            query = {}
            
            if patient_name:
                query["patient_info.full_name"] = {"$regex": patient_name, "$options": "i"}
            if doctor:
                query["appointment_details.doctor"] = {"$regex": doctor, "$options": "i"}
            if date:
                query["appointment_details.date"] = date
            
            appointments = list(self.db.appointments.find(query))
            return appointments
            
        except Exception as e:
            logger.error(f"Error getting appointments: {e}")
            return []
    
    def update_appointment_status(self, appointment_id: str, status: str) -> bool:
        """Update appointment status"""
        try:
            result = self.db.appointments.update_one(
                {"appointment_id": appointment_id},
                {"$set": {"appointment_details.status": status, "updated_at": datetime.now().isoformat()}}
            )
            return result.modified_count > 0
        except Exception as e:
            logger.error(f"Error updating appointment status: {e}")
            return False
    
    def get_upcoming_appointments(self, days_ahead: int = 7) -> List[Dict]:
        """Get appointments for reminder system"""
        try:
            # Get appointments in the next N days
            today = datetime.now().date()
            end_date = today + timedelta(days=days_ahead)
            
            # In a real implementation, you'd filter by date range
            # For now, return all scheduled appointments
            appointments = list(self.db.appointments.find({
                "appointment_details.status": "scheduled"
            }))
            
            return appointments
            
        except Exception as e:
            logger.error(f"Error getting upcoming appointments: {e}")
            return []
    
    def export_appointments_to_excel(self, filename: str = None) -> str:
        """Export appointments to Excel for admin review"""
        try:
            if not filename:
                filename = f"appointments_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
            
            appointments = self.get_appointments()
            
            if not appointments:
                logger.warning("No appointments to export")
                return None
            
            # Flatten appointment data for Excel
            export_data = []
            for apt in appointments:
                row = {
                    'Appointment ID': apt.get('appointment_id'),
                    'Patient Name': apt.get('patient_info', {}).get('full_name'),
                    'Patient DOB': apt.get('patient_info', {}).get('date_of_birth'),
                    'Patient Phone': apt.get('patient_info', {}).get('phone'),
                    'Patient Email': apt.get('patient_info', {}).get('email'),
                    'Doctor': apt.get('appointment_details', {}).get('doctor'),
                    'Specialty': apt.get('appointment_details', {}).get('specialty'),
                    'Date': apt.get('appointment_details', {}).get('date'),
                    'Time': apt.get('appointment_details', {}).get('time'),
                    'Duration (min)': apt.get('appointment_details', {}).get('duration_minutes'),
                    'Type': apt.get('appointment_details', {}).get('appointment_type'),
                    'Status': apt.get('appointment_details', {}).get('status'),
                    'Insurance Company': apt.get('insurance_info', {}).get('company'),
                    'Member ID': apt.get('insurance_info', {}).get('member_id'),
                    'Created At': apt.get('created_at')
                }
                export_data.append(row)
            
            # Create Excel file
            df = pd.DataFrame(export_data)
            df.to_excel(filename, index=False, engine='openpyxl')
            
            logger.info(f"Appointments exported to {filename}")
            return filename
            
        except Exception as e:
            logger.error(f"Error exporting appointments: {e}")
            return None