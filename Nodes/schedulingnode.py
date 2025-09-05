from Workflow.state import AppointmentState, update_workflow_progress, mark_demo_feature_complete
from datetime import datetime

def scheduling_node(state: AppointmentState) -> AppointmentState:
    """Show available appointment slots with improved error handling"""
    
    preferred_doctor = state.get("preferred_doctor", "")
    duration = state.get("appointment_duration", 30)
    
    if not preferred_doctor:
        response = "I need to know which doctor you'd like to see first."
        state["current_step"] = "collecting_doctor"
        state["messages"].append({"role": "assistant", "content": response})
        return state
    
    try:
        # Direct MongoDB connection
        from pymongo import MongoClient
        
        client = MongoClient("mongodb://localhost:27017/")
        db = client["medical_scheduling"]
        
        # Get available slots directly (this tests the connection)
        available_slots = list(db.doctors.find({
            "doctor": preferred_doctor,
            "available": "Yes"
        }).limit(5))
        
        print(f"Found {len(available_slots)} slots for {preferred_doctor}")
        
        if available_slots:
            response = f"Here are the available {duration}-minute appointments with {preferred_doctor}:\n\n"
            
            for i, slot in enumerate(available_slots, 1):
                date = slot.get("date", "Unknown date")
                time = slot.get("time", "Unknown time")
                response += f"{i}. {date} at {time}\n"
            
            response += f"\nPlease tell me which appointment time works best for you (e.g., '1' for the first option)."
            
            state["available_slots"] = available_slots
            state["current_step"] = "selecting_slot"
            state = mark_demo_feature_complete(state, "smart_scheduling")
            
        else:
            # No slots found - provide debug info
            all_doctors = list(db.doctors.find())
            print(f"Debug: Total doctor records in DB: {len(all_doctors)}")
            print(f"Debug: Looking for doctor: '{preferred_doctor}'")
            
            response = f"I'm sorry, but I couldn't find any available slots for {preferred_doctor}. "
            response += "Would you like to:\n"
            response += "1. Try a different doctor (Dr. Smith, Dr. Johnson, or Dr. Williams)\n"
            response += "2. Check again later"
            state["current_step"] = "no_availability"
    
    except Exception as e:
        print(f"Detailed scheduling error: {e}")
        print(f"Error type: {type(e).__name__}")
        
        # Provide more specific error handling
        if "ServerSelectionTimeoutError" in str(type(e)):
            response = "Cannot connect to the database. Please ensure MongoDB is running."
        elif "OperationFailure" in str(type(e)):
            response = "Database authentication failed. Please check database credentials."
        else:
            response = f"I'm having trouble accessing the scheduling system. Please try again."
        
        state["current_step"] = "scheduling"
    
    state["messages"].append({"role": "assistant", "content": response})
    return state

def handle_slot_selection(state: AppointmentState) -> AppointmentState:
    """Handle user's appointment slot selection with duplicate booking prevention"""
    
    user_input = state.get("user_input", "").strip()
    available_slots = state.get("available_slots", [])
    patient_name = state.get("patient_name", "")
    
    # CRITICAL: Check for existing appointments FIRST
    if check_existing_appointment(patient_name):
        response = f"I found that {patient_name} already has an appointment scheduled with us. "
        response += "You can only have one active appointment at a time. "
        response += "Would you like to:\n"
        response += "1. Cancel your existing appointment and book a new one\n"
        response += "2. Keep your existing appointment\n"
        response += "3. Reschedule your existing appointment"
        
        state["current_step"] = "handle_existing_appointment"
        state["messages"].append({"role": "assistant", "content": response})
        return state
    
    # Validate slots still exist
    if not available_slots:
        response = "Sorry, the available slots have expired. Let me refresh the schedule..."
        state["current_step"] = "scheduling"
        state["messages"].append({"role": "assistant", "content": response})
        return state
    
    # Validate input format
    if not user_input:
        response = f"Please select a number between 1 and {len(available_slots)}."
        state["messages"].append({"role": "assistant", "content": response})
        return state
    
    try:
        # Handle different input formats
        if user_input.lower() in ["first", "1st", "one"]:
            selection = 0
        elif user_input.lower() in ["second", "2nd", "two"]:
            selection = 1
        elif user_input.isdigit():
            selection = int(user_input) - 1
        else:
            response = f"Please enter a number between 1 and {len(available_slots)}."
            state["messages"].append({"role": "assistant", "content": response})
            return state
        
        # Validate selection range
        if 0 <= selection < len(available_slots):
            selected_slot = available_slots[selection]
            
            # Double-check slot is still available
            if not validate_slot_still_available(selected_slot):
                response = "Sorry, that appointment slot just became unavailable. Here are updated options:"
                state["current_step"] = "scheduling"
                state["messages"].append({"role": "assistant", "content": response})
                return state
            
            # Store the selected appointment
            state["appointment_date"] = selected_slot.get("date")
            state["appointment_time"] = selected_slot.get("time")
            
            response = f"Perfect! You've selected:\n\n"
            response += f"📅 **{selected_slot.get('date')} at {selected_slot.get('time')}**\n"
            response += f"👨‍⚕️ **Doctor:** {state.get('preferred_doctor')}\n"
            response += f"⏱️ **Duration:** {state.get('appointment_duration')} minutes\n\n"
            response += f"Now I need your insurance information to complete the booking.\n"
            response += f"What's your insurance carrier?"
            
            state["current_step"] = "insurance"
            state["status"] = "collecting_insurance"
            state = update_workflow_progress(state, "slot_selection")
            
        else:
            response = f"Please select a valid option between 1 and {len(available_slots)}."
            
    except ValueError:
        response = "Please enter a valid number to select your appointment time."
    except Exception as e:
        response = "I encountered an error processing your selection. Please try again."
        print(f"Slot selection error: {e}")
    
    state["messages"].append({"role": "assistant", "content": response})
    return state

def check_existing_appointment(patient_name):
    """Check if patient already has an appointment in the appointments collection"""
    try:
        from pymongo import MongoClient
        
        client = MongoClient("mongodb://localhost:27017/")
        db = client["medical_scheduling"]
        
        # Check appointments collection for existing booking
        existing_appointment = db.appointments.find_one({
            "patient_name": {"$regex": patient_name, "$options": "i"}
        })
        
        if existing_appointment:
            print(f"Found existing appointment for {patient_name}: {existing_appointment}")
            return True
        
        return False
        
    except Exception as e:
        print(f"Error checking existing appointments: {e}")
        return False  # If check fails, allow booking to proceed

def validate_slot_still_available(slot):
    """Verify that the selected slot is still available in the database"""
    try:
        from pymongo import MongoClient
        
        client = MongoClient("mongodb://localhost:27017/")
        db = client["medical_scheduling"]
        
        # Check if slot still exists and is available
        current_slot = db.doctors.find_one({
            "doctor": slot.get("doctor"),
            "date": slot.get("date"),
            "time": slot.get("time"),
            "available": "Yes"
        })
        
        return current_slot is not None
        
    except Exception as e:
        print(f"Error validating slot availability: {e}")
        return False

def handle_existing_appointment(state: AppointmentState) -> AppointmentState:
    """Handle cases where patient already has an appointment"""
    user_input = state.get("user_input", "").strip()
    patient_name = state.get("patient_name", "")
    
    if user_input == "1":
        # Cancel existing and proceed with new booking
        if cancel_existing_appointment(patient_name):
            response = "I've cancelled your existing appointment. Let's proceed with booking a new one."
            state["current_step"] = "scheduling"
        else:
            response = "I had trouble cancelling your existing appointment. Please contact us directly."
            
    elif user_input == "2":
        # Keep existing appointment
        response = "Understood. Your existing appointment remains scheduled. Is there anything else I can help you with?"
        state["current_step"] = "completed"
        
    elif user_input == "3":
        # Reschedule existing
        response = "Let me show you available times to reschedule your existing appointment."
        state["current_step"] = "scheduling"
        
    else:
        response = "Please select 1, 2, or 3 from the options above."
    
    state["messages"].append({"role": "assistant", "content": response})
    return state

def cancel_existing_appointment(patient_name):
    """Cancel patient's existing appointment"""
    try:
        from pymongo import MongoClient
        
        client = MongoClient("mongodb://localhost:27017/")
        db = client["medical_scheduling"]
        
        # Remove from appointments collection
        result = db.appointments.delete_one({
            "patient_name": {"$regex": patient_name, "$options": "i"}
        })
        
        return result.deleted_count > 0
        
    except Exception as e:
        print(f"Error cancelling appointment: {e}")
        return False