# nodes/lookup_node.py
from state import AgentState
from connection import get_database
from datetime import datetime

class LookupNode:
    def __init__(self):
        self.db = get_database()
        self.patients_collection = self.db.patients
        self.doctors_collection = self.db.doctors
    
    def process(self, state: AgentState, config=None) -> AgentState:
        """Look up patient in database and determine new vs returning"""
        
        patient_name = getattr(state, 'patient_name', '')
        patient_dob = getattr(state, 'patient_dob', '')
        
        if not patient_name or not patient_dob:
            response = "I still need your complete information. Please provide your full name and date of birth."
            
            # Ensure messages is a list
            if not hasattr(state, 'messages') or not isinstance(state.messages, list):
                state.messages = []
            state.messages.append({"role": "assistant", "content": response})
            return state
        
        try:
            # Search for existing patient
            patient = self._lookup_patient(patient_name, patient_dob)
            
            if patient:
                # Returning patient
                state.is_existing_patient = True
                state.patient_id = str(patient["_id"])
                state.appointment_duration = 30  # 30 minutes for returning patients
                
                # Update contact info from database if available
                patient_phone = getattr(state, 'patient_phone', '')
                patient_email = getattr(state, 'patient_email', '')
                state.patient_phone = patient.get("phone", patient_phone)
                state.patient_email = patient.get("email", patient_email)
                
                response = f"Welcome back, {patient_name}! I found your record. Since you're a returning patient, your appointment will be scheduled for 30 minutes."
                
            else:
                # New patient
                state.is_existing_patient = False
                state.appointment_duration = 60  # 60 minutes for new patients
                
                # Create new patient record
                patient_id = self._create_new_patient(state)
                state.patient_id = patient_id
                
                response = f"Welcome {patient_name}! I see you're a new patient. Your appointment will be scheduled for 60 minutes to allow time for initial consultation."
            
            # Load available doctors
            doctors = self._get_available_doctors()
            state.doctors_list = doctors
            
            preferred_doctor = getattr(state, 'preferred_doctor', '')
            if preferred_doctor:
                # Check if preferred doctor exists
                preferred_doctor_record = self._find_doctor(preferred_doctor)
                if preferred_doctor_record:
                    state.doctor_id = str(preferred_doctor_record["_id"])
                    response += f"\n\nI see you'd like to see {preferred_doctor}. Let me check their availability."
                else:
                    available_doctor_names = [doc.get("doctor", doc.get("name", "Unknown")) for doc in doctors]
                    response += f"\n\nI couldn't find {preferred_doctor}. Our available doctors are: {', '.join(available_doctor_names)}. Who would you like to see?"
            else:
                available_doctor_names = [doc.get("doctor", doc.get("name", "Unknown")) for doc in doctors]
                response += f"\n\nOur available doctors are: {', '.join(available_doctor_names)}. Who would you like to see?"
            
            state.current_step = "scheduling"
            
            if not hasattr(state, 'messages') or not isinstance(state.messages, list):
                state.messages = []
            state.messages.append({"role": "assistant", "content": response})
            
        except Exception as e:
            # Ensure errors is a list
            if not hasattr(state, 'errors') or not isinstance(state.errors, list):
                state.errors = []
            state.errors.append(f"Database lookup error: {str(e)}")
            
            response = "I'm having trouble accessing our records right now. Let me try to help you schedule anyway. Which doctor would you like to see?"
            
            if not hasattr(state, 'messages') or not isinstance(state.messages, list):
                state.messages = []
            state.messages.append({"role": "assistant", "content": response})
        
        return state
    
    def _lookup_patient(self, name: str, dob: str):
        """Search for patient in database"""
        try:
            # Try to find patient by full_name and date_of_birth (matching your actual field names)
            patient = self.patients_collection.find_one({
                "$or": [
                    {"full_name": {"$regex": name, "$options": "i"}},  # Case insensitive search
                    {"name": {"$regex": name, "$options": "i"}}  # Fallback to "name" field
                ],
                "$or": [
                    {"date_of_birth": dob},
                    {"dob": dob}  # Fallback to "dob" field
                ]
            })
            return patient
        except Exception as e:
            print(f"Error looking up patient: {e}")
            return None
    
    def _create_new_patient(self, state: AgentState):
        """Create new patient record"""
        try:
            new_patient = {
                "full_name": getattr(state, 'patient_name', ''),
                "name": getattr(state, 'patient_name', ''),  # Backup field
                "date_of_birth": getattr(state, 'patient_dob', ''),
                "dob": getattr(state, 'patient_dob', ''),  # Backup field
                "phone": getattr(state, 'patient_phone', ''),
                "email": getattr(state, 'patient_email', ''),
                "created_date": datetime.now(),
                "is_new_patient": True,
                "is_returning_patient": False,
                "last_visit_date": None
            }
            
            result = self.patients_collection.insert_one(new_patient)
            return str(result.inserted_id)
            
        except Exception as e:
            print(f"Error creating new patient: {e}")
            return None
    
    def _get_available_doctors(self):
        """Get list of available doctors"""
        try:
            doctors = list(self.doctors_collection.find({"available": {"$ne": "No"}}))
            return doctors
        except Exception as e:
            print(f"Error fetching doctors: {e}")
            return []
    
    def _find_doctor(self, doctor_name: str):
        """Find specific doctor by name"""
        try:
            doctor = self.doctors_collection.find_one({
                "$or": [
                    {"doctor": {"$regex": doctor_name, "$options": "i"}},
                    {"name": {"$regex": doctor_name, "$options": "i"}}
                ]
            })
            return doctor
        except Exception as e:
            print(f"Error finding doctor: {e}")
            return None