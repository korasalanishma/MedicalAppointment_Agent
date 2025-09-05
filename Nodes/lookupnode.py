from Workflow.state import AppointmentState

def lookup_node(state: AppointmentState) -> AppointmentState:
    """Search for patient and assign correct appointment duration based on returning status"""
    
    patient_name = state.get("patient_name")
    
    if not patient_name:
        response = "I'm missing patient name. Let me start over..."
        state["current_step"] = "greeting"
        state["messages"].append({"role": "assistant", "content": response})
        return state
    
    try:
        from pymongo import MongoClient
        client = MongoClient("mongodb://localhost:27017/")
        db = client["medical_scheduling"]
        
        # Search for patient by name
        patient = db.patients.find_one({
            "full_name": {"$regex": patient_name, "$options": "i"}
        })
        
        if patient:
            # Get the returning status from database
            is_returning_patient = patient.get("is_returning_patient")
            
            # Debug output
            print(f"Patient found: {patient.get('full_name')}")
            print(f"is_returning_patient value: {is_returning_patient}")
            print(f"Type: {type(is_returning_patient)}")
            
            # CLEAR LOGIC: Check if returning patient is TRUE or FALSE
            if is_returning_patient is True:
                # Returning patient = TRUE = 30 minutes
                state["patient_type"] = "RETURNING"
                state["appointment_duration"] = 30
                last_visit = patient.get("last_visit_date", "Unknown")
                response = f"Great! I found you in our system. You're a returning patient.\n\n"
                response += f"📋 **Returning Patient Information:**\n"
                response += f"- Last visit: {last_visit}\n"
                response += f"- Appointment duration: 30 minutes\n\n"
                
            elif is_returning_patient is False:
                # Returning patient = FALSE = 60 minutes (NEW patient)
                state["patient_type"] = "NEW"
                state["appointment_duration"] = 60
                response = f"I found you in our system, but you're marked as a new patient.\n\n"
                response += f"📋 **New Patient Information:**\n"
                response += f"- Appointment duration: 60 minutes\n"
                response += f"- You'll receive intake forms after booking\n\n"
                
            else:
                # Handle unexpected values (null, undefined, etc.)
                state["patient_type"] = "NEW"
                state["appointment_duration"] = 60
                response = f"Found you in system but status unclear. Treating as new patient.\n\n"
                response += f"📋 **New Patient Information:**\n"
                response += f"- Appointment duration: 60 minutes\n\n"
            
            # Store patient details
            state["patient_id"] = str(patient["_id"])
            state["patient_phone"] = patient.get("phone", "")
            state["patient_email"] = patient.get("email", "")
            
        else:
            # Patient not found in database = NEW patient = 60 minutes
            state["patient_type"] = "NEW"
            state["appointment_duration"] = 60
            response = f"Welcome! You're a new patient with us.\n\n"
            response += f"📋 **New Patient Information:**\n"
            response += f"- Appointment duration: 60 minutes\n"
            response += f"- You'll receive intake forms after booking\n\n"
        
        # Add scheduling message
        response += f"Let me check {state.get('preferred_doctor', 'your doctor')}'s availability for available time slots..."
        
        # Set next step
        state["current_step"] = "scheduling"
        state["status"] = "ready_for_scheduling"
        
    except Exception as e:
        print(f"Database error: {e}")
        response = "I encountered an error while searching for your records. Let me try again..."
        state["current_step"] = "lookup"
    
    state["messages"].append({"role": "assistant", "content": response})
    return state