# models/state.py
from typing import Optional, List, Dict, Any
from datetime import datetime

class AgentState:
    """Agent state class for medical scheduling system"""
    
    def __init__(self):
        # Conversation tracking
        self.messages: List[Dict[str, str]] = []
        self.current_step: str = ""
        self.user_input: str = ""
        
        # Patient information
        self.patient_name: Optional[str] = None
        self.patient_dob: Optional[str] = None
        self.patient_phone: Optional[str] = None
        self.patient_email: Optional[str] = None
        self.is_existing_patient: Optional[bool] = None
        self.patient_id: Optional[str] = None
        
        # Appointment details
        self.preferred_doctor: Optional[str] = None
        self.doctor_id: Optional[str] = None
        self.appointment_date: Optional[str] = None
        self.appointment_time: Optional[str] = None
        self.appointment_duration: Optional[int] = None  # 30 or 60 minutes
        self.location: Optional[str] = None
        
        # Insurance information
        self.insurance_carrier: Optional[str] = None
        self.member_id: Optional[str] = None
        self.group_number: Optional[str] = None
        
        # System data
        self.available_slots: Optional[List[Dict]] = None
        self.doctors_list: Optional[List[Dict]] = None
        self.appointment_confirmed: Optional[bool] = None
        self.confirmation_details: Optional[Dict] = None
        
        # Additional fields that might be needed
        self.appointment_id: Optional[str] = None
        self.calendar_integration_success: Optional[bool] = None
        self.reminders_scheduled: Optional[bool] = None
        self.calendly_booking: Optional[Dict] = None
        
        # Error handling
        self.errors: List[str] = []
        self.retry_count: int = 0
        
        # Flow control
        self.next_action: Optional[str] = None
    
    def get(self, key: str, default=None):
        """Dictionary-style get method for compatibility"""
        return getattr(self, key, default)
    
    def __getitem__(self, key):
        """Dictionary-style access for compatibility"""
        return getattr(self, key)
    
    def __setitem__(self, key, value):
        """Dictionary-style setting for compatibility"""
        setattr(self, key, value)
    
    def __contains__(self, key):
        """Support 'in' operator"""
        return hasattr(self, key)