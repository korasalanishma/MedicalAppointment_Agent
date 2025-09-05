from Workflow.state import AppointmentState

def insurance_node(state: AppointmentState) -> AppointmentState:
    """Collect and validate insurance information based on patient database"""
    
    user_input = state.get("user_input", "").strip()
    current_step = state.get("current_step", "insurance")
    patient_name = state.get("patient_name", "")
    
    # Collecting insurance carrier
    if current_step == "insurance" and user_input:
        # Check if patient exists in database first
        patient_data = get_patient_from_database(patient_name)
        
        if patient_data:
            # EXISTING PATIENT - Must match exact insurance carrier
            db_insurance = patient_data.get("insurance_company", "").strip().lower()
            user_insurance = user_input.strip().lower()
            
            if db_insurance == user_insurance:
                # Exact match found
                state["insurance_carrier"] = user_input
                response = f"Thank you! Your insurance carrier is {user_input}.\n\n"
                response += "What's your member ID number?"
                state["current_step"] = "collecting_member_id"
            else:
                # Insurance carrier doesn't match exactly
                response = f"No insurance with this carrier name. Please provide the exact insurance carrier name from your records."
                # Don't change the step, keep asking for correct carrier
        else:
            # NEW PATIENT - Accept any carrier name
            state["insurance_carrier"] = user_input
            response = f"Thank you! Your insurance carrier is {user_input}.\n\n"
            response += "What's your member ID number?"
            state["current_step"] = "collecting_member_id"
    
    # Collecting member ID
    elif current_step == "collecting_member_id" and user_input:
        # First validate member ID format (6-9 digits rule)
        if not validate_member_id_format(user_input):
            response = "Please provide a valid member ID (should be 6-9 digits only):"
            # Don't change step, keep asking for valid format
        else:
            # Format is valid, now check against database if patient exists
            patient_data = get_patient_from_database(patient_name)
            
            if patient_data:
                # EXISTING PATIENT - Must match exact member ID
                db_member_id = str(patient_data.get("member_id", "")).strip()
                user_member_id = user_input.strip()
                
                if db_member_id == user_member_id:
                    # Exact match found
                    state["member_id"] = user_input
                    response = f"Got it! Member ID: {user_input}\n\n"
                    response += "What's your group number? (If you don't have one, just type 'none')"
                    state["current_step"] = "collecting_group_number"
                else:
                    # Member ID doesn't match exactly
                    response = "No insurance with this member ID. Please provide the correct member ID from your insurance card."
                    # Don't change step, keep asking for correct member ID
            else:
                # NEW PATIENT - Accept any valid member ID (already validated format above)
                state["member_id"] = user_input
                response = f"Got it! Member ID: {user_input}\n\n"
                response += "What's your group number? (If you don't have one, just type 'none')"
                state["current_step"] = "collecting_group_number"
    
    # Collecting group number
    elif current_step == "collecting_group_number" and user_input:
        state["group_number"] = user_input if user_input.lower() != "none" else "N/A"
        
        # All information collected - show summary
        patient_type = "Returning Patient" if get_patient_from_database(patient_name) else "New Patient"
        duration = "30 minutes" if get_patient_from_database(patient_name) else "60 minutes"
        
        response = "Perfect! I have all your information. Let me confirm your appointment:\n\n"
        response += "📋 **Appointment Summary:**\n"
        response += f"- **Patient:** {state.get('patient_name')} ({patient_type})\n"
        response += f"- **Doctor:** {state.get('preferred_doctor')}\n"
        response += f"- **Date & Time:** {state.get('appointment_date')} at {state.get('appointment_time')}\n"
        response += f"- **Duration:** {duration}\n"
        response += f"- **Insurance:** {state.get('insurance_carrier')}\n"
        response += f"- **Member ID:** {state.get('member_id')}\n"
        response += f"- **Group Number:** {state.get('group_number')}\n\n"
        response += "Would you like me to confirm this appointment? (Type 'yes' to confirm or 'no' to make changes)"
        
        # Store duration and patient type in state
        state["appointment_duration"] = duration
        state["patient_type"] = patient_type
        state["current_step"] = "confirming_appointment"
        state["status"] = "ready_for_confirmation"
    
    else:
        # No input or wrong step
        if current_step == "insurance":
            response = "I need your insurance carrier name. What's your insurance company?"
        elif current_step == "collecting_member_id":
            response = "Please provide your member ID number (6-9 digits):"
        elif current_step == "collecting_group_number":
            response = "Please provide your group number (or type 'none' if you don't have one):"
        else:
            response = "I didn't receive your insurance information. Could you please provide it?"
    
    state["messages"].append({
        "role": "assistant",
        "content": response
    })
    
    return state

def get_patient_from_database(patient_name):
    """Get patient data from database"""
    try:
        from Database.connection import get_database
        db = get_database()
        
        if not db:
            return None
        
        # Search for exact patient name match (case insensitive)
        patient = db.patients.find_one({
            "full_name": {"$regex": f"^{patient_name}$", "$options": "i"}
        })
        
        return patient
        
    except Exception as e:
        print(f"Database error: {e}")
        return None

def validate_member_id_format(member_id):
    """Validate member ID format - must be 6 to 9 digits only"""
    if not member_id:
        return False
    
    # Remove any spaces and dashes
    clean_id = member_id.replace(" ", "").replace("-", "")
    
    # Must be all digits
    if not clean_id.isdigit():
        return False
    
    # Must be exactly 6-9 digits
    if len(clean_id) < 6 or len(clean_id) > 9:
        return False
    
    return True