from Workflow.state import AppointmentState, update_workflow_progress, mark_demo_feature_complete

def form_distribution_node(state: AppointmentState) -> AppointmentState:
    """Handle form distribution for new patients only"""
    
    # Check if patient is new - only new patients get forms
    is_new_patient = not state.get("is_returning_patient", False)
    
    if not is_new_patient:
        # Skip form distribution for returning patients
        response = "As a returning patient, you don't need to complete intake forms again. "
        response += "Your information is already on file.\n\n"
        response += "Moving to appointment reminders setup..."
        
        state["current_step"] = "reminder_setup"
        state = update_workflow_progress(state, "form_distribution")
        state = mark_demo_feature_complete(state, "form_distribution")
        
        state["messages"].append({
            "role": "assistant",
            "content": response
        })
        
        return state
    
    # Form distribution logic for NEW PATIENTS only
    user_input = state.get("user_input", "").strip().lower()
    
    if user_input in ["now", "yes", "fill", "forms", "open", "view"]:
        # Display forms in Streamlit interface
        response = "📋 **Opening Patient Intake Forms**\n\n"
        response += "As a new patient, please complete all required fields in the form below. "
        response += "This information helps us provide you with the best possible care.\n\n"
        response += "**Form Options:**\n"
        response += "- **Download**: Save the PDF to your device and fill it out\n"
        response += "- **View**: Open the form in your browser to review\n\n"
        response += "**Note:** All fields marked with * are required."
        
        # Set flag for Streamlit to display the form - ONLY for new patients
        state["show_forms"] = True
        state["current_step"] = "filling_forms"
        
        # UPDATED: Also set flag to trigger PDF display
        state["trigger_pdf_display"] = True
        
    elif user_input in ["email", "later", "send", "mail"]:
        # Send forms by email (simulated) - ONLY for new patients
        patient_email = state.get("patient_email", "")
        response = f"📧 **Forms Sent Successfully**\n\n"
        response += f"New patient intake forms have been sent to: {patient_email}\n\n"
        response += "**Important:**\n"
        response += "- Please complete the forms at least 24 hours before your appointment\n"
        response += "- If you don't receive the email within 10 minutes, check your spam folder\n"
        response += "- You can also complete the forms when you arrive (please arrive 15 minutes early)\n\n"
        response += "**Next Steps:**\n"
        response += "- Automated appointment reminders will be sent\n"
        response += "- Bring valid ID and insurance card to your appointment\n\n"
        response += "Thank you for choosing our medical center!"
        
        # Mark forms as sent and move to reminder setup
        state["forms_sent"] = True
        state["forms_sent_by_email"] = True
        state["current_step"] = "reminder_setup"
        
        # Update workflow progress
        state = update_workflow_progress(state, "form_distribution")
        state = mark_demo_feature_complete(state, "form_distribution")
        
    elif user_input in ["download", "save"]:
        # Direct download option - ONLY for new patients
        response = "💾 **Form Download Ready**\n\n"
        response += "Your patient intake form is ready for download. "
        response += "Please use the download button above to save the PDF to your device.\n\n"
        response += "**After downloading:**\n"
        response += "- Fill out all required fields (marked with *)\n"
        response += "- Save the completed form\n"
        response += "- Bring it to your appointment or submit it 24 hours before your visit\n\n"
        response += "**Important Pre-Visit Instructions:**\n"
        response += "If allergy testing is planned, stop antihistamines 7 days before your appointment."
        
        # Keep forms visible for download
        state["show_forms"] = True
        state["current_step"] = "filling_forms"
        
        # UPDATED: Set flag to automatically show PDF display
        state["trigger_pdf_display"] = True
        
    else:
        # Invalid input - ask for clarification (NEW PATIENTS only)
        response = "As a new patient, please choose how you'd like to handle your intake forms:\n\n"
        response += "**Options:**\n"
        response += "- Type **'now'** to view and download forms immediately\n"
        response += "- Type **'email'** to receive forms by email\n"
        response += "- Type **'download'** to download the form directly\n\n"
        response += "How would you prefer to complete your patient intake forms?"
    
    state["messages"].append({
        "role": "assistant",
        "content": response
    })
    
    return state

def handle_form_completion(state: AppointmentState) -> AppointmentState:
    """Handle when NEW patient completes the form in Streamlit"""
    
    # Double-check this is for a new patient
    is_new_patient = not state.get("is_returning_patient", False)
    
    if not is_new_patient:
        # This shouldn't happen, but handle gracefully
        response = "Form completion not required for returning patients."
        state["messages"].append({
            "role": "assistant",
            "content": response
        })
        return state
    
    # This function is called from main.py when NEW patient submits form
    response = "✅ **Forms Completed Successfully!**\n\n"
    response += "Thank you for completing your new patient intake forms. "
    response += "Your information has been securely saved to your medical record.\n\n"
    response += "**What's Next:**\n"
    response += "- Your appointment is confirmed and ready\n"
    response += "- Automated reminders will be sent before your visit\n"
    response += "- Please arrive 15 minutes early for check-in\n"
    response += "- Bring valid ID and insurance card\n\n"
    response += "**Important Pre-Visit Instructions:**\n"
    response += "If allergy testing is planned, stop antihistamines 7 days before your appointment.\n\n"
    response += "**Appointment Summary:**\n"
    response += f"- Patient: {state.get('patient_name', 'N/A')} (New Patient)\n"
    response += f"- Date: {state.get('appointment_date', 'TBD')}\n"
    response += f"- Time: {state.get('appointment_time', 'TBD')}\n"
    response += f"- Doctor: {state.get('preferred_doctor', 'TBD')}\n"
    response += f"- Duration: 60 minutes (New Patient Appointment)\n\n"
    response += "Thank you for choosing our medical center!"
    
    # Mark forms as completed and move to reminder setup
    state["forms_completed"] = True
    state["show_forms"] = False
    state["current_step"] = "reminder_setup"
    
    # UPDATED: Clear PDF display flags
    state["trigger_pdf_display"] = False
    if "show_pdf_viewer" in state:
        del state["show_pdf_viewer"]
    
    # Update workflow progress
    state = update_workflow_progress(state, "form_completion")
    state = mark_demo_feature_complete(state, "form_distribution")
    
    state["messages"].append({
        "role": "assistant",
        "content": response
    })
    
    return state

def handle_form_download(state: AppointmentState) -> AppointmentState:
    """Handle when NEW patient downloads the form"""
    
    # Check if patient is new
    is_new_patient = not state.get("is_returning_patient", False)
    
    if not is_new_patient:
        response = "Form download not required for returning patients."
        state["messages"].append({
            "role": "assistant",
            "content": response
        })
        return state
    
    response = "📥 **Form Downloaded Successfully!**\n\n"
    response += "You have successfully downloaded the new patient intake form. "
    response += "Please complete it and bring it to your appointment.\n\n"
    response += "**Next Steps:**\n"
    response += "1. Fill out all required fields (marked with *)\n"
    response += "2. Save the completed form\n"
    response += "3. Bring it to your appointment or submit online 24 hours before\n\n"
    response += "**Reminder:** Please arrive 15 minutes early if bringing the completed form to your appointment."
    
    # Mark forms as downloaded
    state["forms_downloaded"] = True
    
    state["messages"].append({
        "role": "assistant", 
        "content": response
    })
    
    return state

def handle_form_viewing(state: AppointmentState) -> AppointmentState:
    """Handle when NEW patient views the form in browser"""
    
    # Check if patient is new
    is_new_patient = not state.get("is_returning_patient", False)
    
    if not is_new_patient:
        response = "Form viewing not required for returning patients."
        state["messages"].append({
            "role": "assistant",
            "content": response
        })
        return state
    
    response = "👁️ **Form Opened for Viewing**\n\n"
    response += "The new patient intake form is now displayed above. "
    response += "Please review all sections to understand what information you'll need to provide.\n\n"
    response += "**Form Sections Include:**\n"
    response += "- Patient Information (name, contact details)\n"
    response += "- Emergency Contact\n"
    response += "- Insurance Information\n"
    response += "- Chief Complaint & Symptoms\n"
    response += "- Allergy History\n"
    response += "- Current Medications\n"
    response += "- Medical History\n"
    response += "- Pre-visit Instructions\n\n"
    response += "When ready, please download the form to fill it out."
    
    # Mark forms as viewed
    state["forms_viewed"] = True
    
    # UPDATED: Set flag to automatically trigger PDF display
    state["trigger_pdf_display"] = True
    
    state["messages"].append({
        "role": "assistant",
        "content": response
    })
    
    return state

def check_patient_type_for_forms(state: AppointmentState) -> bool:
    """Helper function to check if patient needs forms"""
    return not state.get("is_returning_patient", False)