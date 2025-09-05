from typing import TypedDict, List, Optional, Dict, Any
from datetime import datetime

class AppointmentState(TypedDict, total=False):
    # Patient Information
    patient_name: Optional[str]
    patient_dob: Optional[str]
    patient_phone: Optional[str]
    patient_email: Optional[str]
    patient_id: Optional[str]
    
    # Medical Information
    preferred_doctor: Optional[str]
    clinic_location: Optional[str]
    patient_type: Optional[str]  # "NEW" or "RETURNING"
    appointment_duration: Optional[int]  # 30 or 60 minutes
    
    # Scheduling Information
    appointment_date: Optional[str]
    appointment_time: Optional[str]
    available_slots: Optional[List[dict]]
    confirmation_number: Optional[str]
    
    # Insurance Information (Case Study Requirement)
    insurance_carrier: Optional[str]
    insurance_member_id: Optional[str]
    insurance_group_number: Optional[str]
    insurance_verified: Optional[bool]
    
    # Form Distribution (Case Study Requirement)
    forms_sent: Optional[bool]
    forms_completed: Optional[bool]
    form_templates: Optional[List[str]]
    form_sent_timestamp: Optional[str]
    
    # Reminder System (Case Study Requirement)
    reminders_scheduled: Optional[bool]
    reminder_1_sent: Optional[bool]  # Regular reminder
    reminder_2_sent: Optional[bool]  # Action reminder (forms check)
    reminder_3_sent: Optional[bool]  # Final reminder (confirmation check)
    reminder_schedule: Optional[List[Dict[str, Any]]]
    
    # Calendly Integration (Case Study Requirement)
    calendar_synced: Optional[bool]
    calendly_event_id: Optional[str]
    calendar_invite_sent: Optional[bool]
    doctor_calendar_blocked: Optional[bool]
    
    # Excel Export & Admin (Case Study Requirement)
    excel_exported: Optional[bool]
    export_timestamp: Optional[str]
    admin_notified: Optional[bool]
    
    # LLM Processing Metadata
    llm_extraction_attempts: Optional[int]
    llm_extraction_errors: Optional[List[str]]
    llm_confidence_scores: Optional[Dict[str, float]]
    
    # Process Tracking
    current_step: Optional[str]
    messages: List[dict]
    
    # User input
    user_input: Optional[str]
    
    # Status
    status: str
    
    # Workflow Progress Tracking
    workflow_steps_completed: Optional[List[str]]
    workflow_current_node: Optional[str]
    
    # Error Handling
    last_error: Optional[str]
    retry_count: Optional[int]
    
    # Demo Features Status
    demo_features: Optional[Dict[str, bool]]  # Track which features are demonstrated
    
    # Mock Data Sources (For Case Study)
    mock_patient_db: Optional[List[Dict[str, Any]]]
    mock_doctor_schedules: Optional[Dict[str, List[Dict[str, Any]]]]
    mock_form_templates: Optional[List[str]]

# Helper functions for state management
def initialize_appointment_state() -> AppointmentState:
    """Initialize a new appointment state with default values"""
    return AppointmentState(
        status="greeting",
        messages=[],
        current_step="greeting",
        workflow_steps_completed=[],
        demo_features={
            "patient_greeting": False,
            "patient_lookup": False,
            "smart_scheduling": False,
            "calendar_integration": False,
            "insurance_collection": False,
            "appointment_confirmation": False,
            "form_distribution": False,
            "reminder_system": False
        },
        llm_extraction_attempts=0,
        llm_extraction_errors=[],
        retry_count=0
    )

def update_workflow_progress(state: AppointmentState, step: str) -> AppointmentState:
    """Update workflow progress tracking"""
    if "workflow_steps_completed" not in state:
        state["workflow_steps_completed"] = []
    
    if step not in state["workflow_steps_completed"]:
        state["workflow_steps_completed"].append(step)
    
    state["workflow_current_node"] = step
    return state

def mark_demo_feature_complete(state: AppointmentState, feature: str) -> AppointmentState:
    """Mark a demo feature as completed"""
    if "demo_features" not in state:
        state["demo_features"] = {}
    
    state["demo_features"][feature] = True
    return state

def add_llm_extraction_error(state: AppointmentState, error: str) -> AppointmentState:
    """Track LLM extraction errors for debugging"""
    if "llm_extraction_errors" not in state:
        state["llm_extraction_errors"] = []
    
    state["llm_extraction_errors"].append(f"{datetime.now().isoformat()}: {error}")
    
    if "llm_extraction_attempts" not in state:
        state["llm_extraction_attempts"] = 0
    state["llm_extraction_attempts"] += 1
    
    return state

def set_llm_confidence_score(state: AppointmentState, field: str, confidence: float) -> AppointmentState:
    """Set confidence score for LLM extraction"""
    if "llm_confidence_scores" not in state:
        state["llm_confidence_scores"] = {}
    
    state["llm_confidence_scores"][field] = confidence
    return state

def schedule_reminder(state: AppointmentState, reminder_type: str, scheduled_time: str) -> AppointmentState:
    """Schedule a reminder in the state"""
    if "reminder_schedule" not in state:
        state["reminder_schedule"] = []
    
    reminder = {
        "type": reminder_type,
        "scheduled_time": scheduled_time,
        "created_at": datetime.now().isoformat(),
        "sent": False
    }
    
    state["reminder_schedule"].append(reminder)
    return state

def get_patient_summary(state: AppointmentState) -> Dict[str, Any]:
    """Get a summary of patient information for display"""
    return {
        "name": state.get("patient_name"),
        "dob": state.get("patient_dob"),
        "phone": state.get("patient_phone"),
        "email": state.get("patient_email"),
        "doctor": state.get("preferred_doctor"),
        "type": state.get("patient_type"),
        "appointment_date": state.get("appointment_date"),
        "appointment_time": state.get("appointment_time"),
        "insurance": {
            "carrier": state.get("insurance_carrier"),
            "member_id": state.get("insurance_member_id"),
            "group": state.get("insurance_group_number")
        },
        "status": {
            "forms_sent": state.get("forms_sent", False),
            "reminders_scheduled": state.get("reminders_scheduled", False),
            "calendar_synced": state.get("calendar_synced", False)
        }
    }

def is_information_complete(state: AppointmentState) -> bool:
    """Check if all required patient information is collected"""
    required_fields = [
        "patient_name", "patient_dob", "patient_phone", 
        "patient_email", "preferred_doctor"
    ]
    
    return all(state.get(field) for field in required_fields)

def get_next_step(state: AppointmentState) -> str:
    """Determine the next step in the workflow"""
    current_step = state.get("current_step", "greeting")
    
    step_order = [
        "greeting",
        "collecting_dob", 
        "collecting_phone",
        "collecting_email",
        "collecting_doctor",
        "lookup",
        "scheduling",
        "selecting_slot",
        "insurance",
        "confirming_appointment",
        "form_distribution",
        "reminder_setup",
        "calendly_integration",
        "completed"
    ]
    
    try:
        current_index = step_order.index(current_step)
        if current_index < len(step_order) - 1:
            return step_order[current_index + 1]
    except ValueError:
        pass
    
    return "completed"