from Workflow.state import AppointmentState, update_workflow_progress, mark_demo_feature_complete
import random
import string
from datetime import datetime

def confirmation_node(state: AppointmentState) -> AppointmentState:
    """Handle final appointment confirmation with patient type checking and form distribution"""
    
    user_input = state.get("user_input", "").strip().lower()
    
    if user_input in ["yes", "y", "confirm", "confirmed"]:
        # Generate confirmation number
        confirmation_number = "APPT-" + ''.join(random.choices(string.digits, k=6))
        state["confirmation_number"] = confirmation_number
        state["status"] = "confirmed"
        
        # Prepare complete appointment data
        appointment_data = {
            "confirmation_number": confirmation_number,
            "patient_name": state.get("patient_name", ""),
            "patient_phone": state.get("patient_phone", ""),
            "patient_email": state.get("patient_email", ""),
            "patient_dob": state.get("patient_dob", ""),
            "preferred_doctor": state.get("preferred_doctor", ""),
            "appointment_date": state.get("appointment_date", ""),
            "appointment_time": state.get("appointment_time", ""),
            "appointment_duration": state.get("appointment_duration", 60),
            "patient_type": state.get("patient_type", "NEW"),
            "insurance_carrier": state.get("insurance_carrier", ""),
            "member_id": state.get("member_id", ""),
            "group_number": state.get("group_number", "N/A"),
            "booking_timestamp": datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            "status": "confirmed",
            "created_by": "AI_Scheduling_Agent"
        }
        
        # Store appointment in database and Excel
        db_success, excel_success = store_appointment_data(appointment_data)
        
        # Create confirmation response
        response = "🎉 **Appointment Confirmed Successfully!**\n\n"
        response += f"📋 **Confirmation Details:**\n"
        response += f"- **Confirmation Number:** {confirmation_number}\n"
        response += f"- **Patient:** {state.get('patient_name', 'N/A')}\n"
        response += f"- **Doctor:** {state.get('preferred_doctor', 'N/A')}\n"
        response += f"- **Date & Time:** {state.get('appointment_date', 'N/A')} at {state.get('appointment_time', 'N/A')}\n"
        response += f"- **Duration:** {state.get('appointment_duration', 60)} minutes\n"
        response += f"- **Patient Type:** {state.get('patient_type', 'NEW')}\n"
        response += f"- **Insurance:** {state.get('insurance_carrier', 'N/A')}\n\n"
        
        response += "✅ **System Updates:**\n"
        if db_success:
            response += "- Appointment saved to database\n"
        else:
            response += "- ⚠️ Database storage failed\n"
            
        if excel_success:
            response += "- Excel report generated\n"
        else:
            response += "- ⚠️ Excel export failed\n"
        
        # Check patient type for form distribution
        patient_type = state.get("patient_type", "NEW")
        
        if patient_type == "NEW":
            # New patient - needs forms
            response += "\n📋 **Patient Forms Required:**\n"
            response += "As a new patient, you need to complete intake forms before your appointment.\n\n"
            response += "Would you like to:\n"
            response += "1. **Fill out forms now** (type 'now')\n"
            response += "2. **Receive forms by email** (type 'email')\n\n"
            response += "Please choose how you'd like to handle your intake forms."
            
            state["current_step"] = "form_distribution"
            state["forms_required"] = True
            
        elif patient_type == "RETURNING":
            # Returning patient - no forms needed
            response += "\n✅ **No additional forms required** (returning patient)\n\n"
            response += "📧 **What's Next:**\n"
            response += "- Confirmation email sent to your registered email\n"
            response += "- Automated reminders will be sent:\n"
            response += "  • 3 days before your appointment\n"
            response += "  • 1 day before your appointment\n"
            response += "  • 4 hours before your appointment\n\n"
            
            response += "⚠️ **Important Reminders:**\n"
            response += "- Please arrive 15 minutes early\n"
            response += "- Bring valid ID and insurance card\n\n"
            
            response += "Thank you for choosing our medical center!"
            
            state["current_step"] = "reminder_setup"
            state["forms_required"] = False
        
        # Update workflow progress
        state = update_workflow_progress(state, "appointment_confirmation")
        state = mark_demo_feature_complete(state, "appointment_confirmation")
        
    elif user_input in ["no", "n", "change", "changes"]:
        response = "No problem! What would you like to change?\n\n"
        response += "**Available Options:**\n"
        response += "1. **Doctor or appointment time** (type 'schedule')\n"
        response += "2. **Insurance information** (type 'insurance')\n"
        response += "3. **Patient contact information** (type 'contact')\n"
        response += "4. **Start over completely** (type 'restart')\n\n"
        response += "Please let me know what you'd like to modify."
        
        state["current_step"] = "making_changes"
        
    else:
        response = "Please respond with:\n"
        response += "- **'yes'** to confirm the appointment\n"
        response += "- **'no'** to make changes\n\n"
        response += "Your response helps me process your request correctly."
    
    state["messages"].append({
        "role": "assistant",
        "content": response
    })
    
    return state

def store_appointment_data(appointment_data):
    """Store appointment in database and Excel file with improved error handling"""
    db_success = False
    excel_success = False
    
    # Try MongoDB storage with multiple approaches
    try:
        # Method 1: Try your existing excelhandler function
        from Utils.excelhandler import store_appointment_in_database
        db_success = store_appointment_in_database(appointment_data)
        print(f"Method 1 - ExcelHandler DB storage: {db_success}")
        
    except ImportError:
        print("ExcelHandler not available, trying direct MongoDB connection...")
        try:
            # Method 2: Direct MongoDB connection as fallback
            from pymongo import MongoClient
            client = MongoClient("mongodb://localhost:27017/")
            db = client["medical_scheduling"]
            
            # Insert the appointment data
            result = db.appointments.insert_one(appointment_data)
            db_success = result.inserted_id is not None
            print(f"Method 2 - Direct MongoDB storage: {db_success}")
            print(f"Inserted ID: {result.inserted_id}")
            print(f"Confirmation number: {appointment_data['confirmation_number']}")
            
        except Exception as db_error:
            print(f"Method 2 - Direct MongoDB error: {db_error}")
            db_success = False
            
    except Exception as handler_error:
        print(f"Method 1 - ExcelHandler error: {handler_error}")
        # Try direct MongoDB as fallback
        try:
            from pymongo import MongoClient
            client = MongoClient("mongodb://localhost:27017/")
            db = client["medical_scheduling"]
            
            result = db.appointments.insert_one(appointment_data)
            db_success = result.inserted_id is not None
            print(f"Fallback - Direct MongoDB storage: {db_success}")
            
        except Exception as fallback_error:
            print(f"Fallback - MongoDB error: {fallback_error}")
            db_success = False
    
    # Try Excel storage
    try:
        from Utils.excelhandler import append_appointment_to_excel
        excel_success = append_appointment_to_excel(appointment_data)
        print(f"Excel storage result: {excel_success}")
        
    except ImportError:
        print("Excel handler not available")
        excel_success = False
        
    except Exception as excel_error:
        print(f"Excel storage error: {excel_error}")
        excel_success = False
    
    # Print final results
    print(f"Final storage results - DB: {db_success}, Excel: {excel_success}")
    
    return db_success, excel_success

def handle_appointment_changes(state: AppointmentState) -> AppointmentState:
    """Handle user requests to modify appointment details"""
    user_input = state.get("user_input", "").strip().lower()
    
    if user_input == "schedule":
        response = "Let me help you change your appointment time. Going back to scheduling..."
        state["current_step"] = "scheduling"
        
    elif user_input == "insurance":
        response = "Let me help you update your insurance information."
        state["current_step"] = "insurance"
        
    elif user_input == "contact":
        response = "Let me help you update your contact information."
        state["current_step"] = "collecting_phone"
        
    elif user_input == "restart":
        response = "Starting over. What's your full name?"
        # Reset relevant state fields
        fields_to_reset = [
            "patient_name", "patient_dob", "patient_phone", "patient_email",
            "preferred_doctor", "appointment_date", "appointment_time",
            "insurance_carrier", "member_id", "group_number"
        ]
        for field in fields_to_reset:
            if field in state:
                del state[field]
        
        state["current_step"] = "greeting"
        state["status"] = "greeting"
        
    else:
        response = "Please choose from: 'schedule', 'insurance', 'contact', or 'restart'"
    
    state["messages"].append({
        "role": "assistant",
        "content": response
    })
    
    return state