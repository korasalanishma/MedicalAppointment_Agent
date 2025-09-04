import re
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional

logger = logging.getLogger(__name__)

class DataValidators:
    """
    Validation functions for medical scheduling data
    Handles patient info, appointment data, and business rules validation
    """
    
    @staticmethod
    def validate_full_name(name: str) -> Tuple[bool, str]:
        """
        Validate patient full name
        Returns: (is_valid, error_message)
        """
        if not name or not name.strip():
            return False, "Full name is required"
        
        name = name.strip()
        
        # Check minimum length
        if len(name) < 2:
            return False, "Full name must be at least 2 characters long"
        
        # Check for valid characters (letters, spaces, hyphens, apostrophes)
        if not re.match(r"^[a-zA-Z\s\-\'\.]+$", name):
            return False, "Full name can only contain letters, spaces, hyphens, and apostrophes"
        
        # Check for at least first and last name
        name_parts = name.split()
        if len(name_parts) < 2:
            return False, "Please provide both first and last name"
        
        return True, ""
    
    @staticmethod
    def validate_date_of_birth(dob: str) -> Tuple[bool, str]:
        """
        Validate date of birth
        Accepts formats: MM-DD-YYYY, MM/DD/YYYY, DD-MM-YYYY, DD/MM/YYYY
        """
        if not dob or not dob.strip():
            return False, "Date of birth is required"
        
        dob = dob.strip()
        
        # Common date formats to try
        date_formats = [
            '%m-%d-%Y',  # MM-DD-YYYY
            '%m/%d/%Y',  # MM/DD/YYYY
            '%d-%m-%Y',  # DD-MM-YYYY
            '%d/%m/%Y',  # DD/MM/YYYY
            '%Y-%m-%d',  # YYYY-MM-DD
            '%m-%d-%y',  # MM-DD-YY
            '%m/%d/%y'   # MM/DD/YY
        ]
        
        parsed_date = None
        for date_format in date_formats:
            try:
                parsed_date = datetime.strptime(dob, date_format)
                break
            except ValueError:
                continue
        
        if not parsed_date:
            return False, "Invalid date format. Please use MM-DD-YYYY or MM/DD/YYYY"
        
        # Check if date is reasonable (not in future, not too old)
        today = datetime.now()
        
        if parsed_date > today:
            return False, "Date of birth cannot be in the future"
        
        # Check if person is not older than 150 years
        age_years = (today - parsed_date).days / 365.25
        if age_years > 150:
            return False, "Date of birth seems too old. Please verify"
        
        # Check if person is not born today (reasonable check)
        if (today - parsed_date).days < 1:
            return False, "Date of birth cannot be today"
        
        return True, ""
    
    @staticmethod
    def validate_phone_number(phone: str) -> Tuple[bool, str]:
        """
        Validate phone number using regex patterns
        Supports US phone numbers primarily
        """
        if not phone or not phone.strip():
            return False, "Phone number is required"
        
        phone = phone.strip()
        
        # Remove common separators for validation
        digits_only = re.sub(r'[\s\-\(\)\.]', '', phone)
        
        # Check if it's all digits (after removing +1 if present)
        if digits_only.startswith('+1'):
            digits_only = digits_only[2:]
        elif digits_only.startswith('1') and len(digits_only) == 11:
            digits_only = digits_only[1:]
        
        # Must be exactly 10 digits
        if not digits_only.isdigit() or len(digits_only) != 10:
            return False, "Phone number must be 10 digits"
        
        # Check area code and exchange code (first digit can't be 0 or 1)
        if digits_only[0] in '01' or digits_only[3] in '01':
            return False, "Invalid phone number format"
        
        # Format the phone number nicely
        formatted_phone = f"({digits_only[:3]}) {digits_only[3:6]}-{digits_only[6:]}"
        
        return True, formatted_phone
    
    @staticmethod
    def validate_email(email: str) -> Tuple[bool, str]:
        """
        Validate email address
        """
        if not email or not email.strip():
            return False, "Email address is required"
        
        email = email.strip().lower()
        
        # Email regex pattern
        email_pattern = re.compile(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$')
        
        if not email_pattern.match(email):
            return False, "Invalid email address format"
        
        return True, email
    
    @staticmethod
    def validate_doctor_selection(doctor_name: str, available_doctors: List[Dict]) -> Tuple[bool, str]:
        """
        Validate doctor selection against available doctors
        """
        if not doctor_name or not doctor_name.strip():
            return False, "Doctor selection is required"
        
        doctor_name = doctor_name.strip()
        
        # Check if doctor exists in available doctors list
        for doctor in available_doctors:
            if doctor.get('doctor', '').lower() == doctor_name.lower():
                return True, ""
        
        return False, f"Doctor '{doctor_name}' is not available. Please select from available doctors."
    
    @staticmethod
    def validate_appointment_date(date_str: str) -> Tuple[bool, str]:
        """
        Validate appointment date
        Must be in future and within reasonable booking window
        """
        if not date_str or not date_str.strip():
            return False, "Appointment date is required"
        
        # Try to parse date
        date_formats = ['%m/%d/%Y', '%m-%d-%Y', '%Y-%m-%d']
        parsed_date = None
        
        for date_format in date_formats:
            try:
                parsed_date = datetime.strptime(date_str.strip(), date_format).date()
                break
            except ValueError:
                continue
        
        if not parsed_date:
            return False, "Invalid date format. Please use MM/DD/YYYY"
        
        today = datetime.now().date()
        
        # Check if date is in the future
        if parsed_date <= today:
            return False, "Appointment date must be in the future"
        
        # Check if date is within 6 months (reasonable booking window)
        max_date = today + timedelta(days=180)
        if parsed_date > max_date:
            return False, "Cannot book appointments more than 6 months in advance"
        
        # Check if it's a weekday (basic business rule)
        if parsed_date.weekday() >= 5:  # Saturday = 5, Sunday = 6
            return False, "Appointments are only available on weekdays (Monday-Friday)"
        
        return True, ""
    
    @staticmethod
    def validate_appointment_time(time_str: str, available_slots: List[str]) -> Tuple[bool, str]:
        """
        Validate appointment time against available slots
        """
        if not time_str or not time_str.strip():
            return False, "Appointment time is required"
        
        time_str = time_str.strip()
        
        # Check if time is in available slots
        if time_str not in available_slots:
            return False, f"Time slot '{time_str}' is not available. Available times: {', '.join(available_slots)}"
        
        return True, ""
    
    @staticmethod
    def validate_insurance_company(insurance_company: str) -> Tuple[bool, str]:
        """
        Validate insurance company name
        """
        if not insurance_company or not insurance_company.strip():
            return False, "Insurance company is required"
        
        insurance_company = insurance_company.strip()
        
        if len(insurance_company) < 2:
            return False, "Insurance company name must be at least 2 characters"
        
        # List of common insurance companies for validation
        known_insurers = [
            "BlueCross BlueShield", "Blue Cross Blue Shield", "BCBS",
            "Aetna", "Cigna", "UnitedHealthcare", "United Healthcare", "UHC",
            "Anthem", "Humana", "Kaiser Permanente", "Kaiser",
            "Medicare", "Medicaid", "Tricare", "GEHA"
        ]
        
        # Check if it's a known insurer (case insensitive)
        is_known = any(insurer.lower() in insurance_company.lower() or 
                      insurance_company.lower() in insurer.lower() 
                      for insurer in known_insurers)
        
        if not is_known:
            logger.warning(f"Unknown insurance company: {insurance_company}")
            # Don't fail validation, just log warning
        
        return True, ""
    
    @staticmethod
    def validate_member_id(member_id: str) -> Tuple[bool, str]:
        """
        Validate insurance member ID
        """
        if not member_id or not member_id.strip():
            return False, "Insurance member ID is required"
        
        member_id = member_id.strip()
        
        # Basic validation - alphanumeric, minimum length
        if len(member_id) < 3:
            return False, "Member ID must be at least 3 characters long"
        
        if not re.match(r'^[a-zA-Z0-9\-]+$', member_id):
            return False, "Member ID can only contain letters, numbers, and hyphens"
        
        return True, ""
    
    @staticmethod
    def validate_group_number(group_number: str) -> Tuple[bool, str]:
        """
        Validate insurance group number (optional field)
        """
        if not group_number or not group_number.strip():
            return True, ""  # Group number is optional
        
        group_number = group_number.strip()
        
        if not re.match(r'^[a-zA-Z0-9\-]+$', group_number):
            return False, "Group number can only contain letters, numbers, and hyphens"
        
        return True, ""
    
    @staticmethod
    def validate_appointment_duration(patient_type: str) -> int:
        """
        Get appointment duration based on patient type
        Returns duration in minutes
        """
        if patient_type.lower() in ['new', 'new_patient', 'new patient']:
            return 60  # 60 minutes for new patients
        elif patient_type.lower() in ['returning', 'returning_patient', 'returning patient']:
            return 30  # 30 minutes for returning patients
        else:
            return 45  # Default duration
    
    @staticmethod
    def validate_complete_appointment_data(appointment_data: Dict) -> Tuple[bool, List[str]]:
        """
        Validate complete appointment data structure
        Returns: (is_valid, list_of_errors)
        """
        errors = []
        
        # Validate patient information
        patient_info = appointment_data.get('patient_info', {})
        
        is_valid, error = DataValidators.validate_full_name(patient_info.get('full_name', ''))
        if not is_valid:
            errors.append(f"Patient name: {error}")
        
        is_valid, error = DataValidators.validate_date_of_birth(patient_info.get('date_of_birth', ''))
        if not is_valid:
            errors.append(f"Date of birth: {error}")
        
        is_valid, error = DataValidators.validate_phone_number(patient_info.get('phone', ''))
        if not is_valid:
            errors.append(f"Phone number: {error}")
        
        is_valid, error = DataValidators.validate_email(patient_info.get('email', ''))
        if not is_valid:
            errors.append(f"Email: {error}")
        
        # Validate appointment details
        apt_details = appointment_data.get('appointment_details', {})
        
        if not apt_details.get('doctor'):
            errors.append("Doctor selection is required")
        
        is_valid, error = DataValidators.validate_appointment_date(apt_details.get('date', ''))
        if not is_valid:
            errors.append(f"Appointment date: {error}")
        
        # Validate insurance information
        insurance_info = appointment_data.get('insurance_info', {})
        
        is_valid, error = DataValidators.validate_insurance_company(insurance_info.get('company', ''))
        if not is_valid:
            errors.append(f"Insurance company: {error}")
        
        is_valid, error = DataValidators.validate_member_id(insurance_info.get('member_id', ''))
        if not is_valid:
            errors.append(f"Member ID: {error}")
        
        return len(errors) == 0, errors
    
    @staticmethod
    def sanitize_input(input_text: str) -> str:
        """
        Sanitize user input to prevent injection attacks
        """
        if not input_text:
            return ""
        
        # Remove potentially dangerous characters
        sanitized = re.sub(r'[<>"\';\\]', '', str(input_text))
        
        # Trim whitespace
        sanitized = sanitized.strip()
        
        return sanitized
    
    @staticmethod
    def format_phone_display(phone: str) -> str:
        """
        Format phone number for display
        """
        try:
            # Remove all non-digit characters
            digits_only = re.sub(r'\D', '', phone)
            
            if len(digits_only) == 10:
                return f"({digits_only[:3]}) {digits_only[3:6]}-{digits_only[6:]}"
            elif len(digits_only) == 11 and digits_only[0] == '1':
                return f"({digits_only[1:4]}) {digits_only[4:7]}-{digits_only[7:]}"
            else:
                return phone
                
        except Exception:
            return phone
    
    @staticmethod
    def calculate_patient_age(date_of_birth: str) -> Optional[int]:
        """
        Calculate patient age from date of birth
        """
        try:
            # Try multiple date formats
            date_formats = ['%m-%d-%Y', '%m/%d/%Y', '%d-%m-%Y', '%d/%m/%Y', '%Y-%m-%d']
            
            dob_date = None
            for date_format in date_formats:
                try:
                    dob_date = datetime.strptime(date_of_birth, date_format)
                    break
                except ValueError:
                    continue
            
            if not dob_date:
                return None
            
            today = datetime.now()
            age = today.year - dob_date.year
            
            # Adjust if birthday hasn't occurred this year
            if (today.month, today.day) < (dob_date.month, dob_date.day):
                age -= 1
            
            return age
            
        except Exception as e:
            logger.error(f"Error calculating age: {e}")
            return None

# Alias for backward compatibility
Validators = DataValidators