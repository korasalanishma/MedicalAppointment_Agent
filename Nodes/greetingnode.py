from Workflow.state import AppointmentState
from Config.llm_config import get_llm
from langchain.schema import HumanMessage

def greeting_node(state: AppointmentState) -> AppointmentState:
    """Collect patient information step by step using LLM"""
    
    user_input = state.get("user_input", "").strip()
    current_step = state.get("current_step", "greeting")
    
    response = ""
    llm = get_llm()
    
    # If just starting and user provided input
    if current_step == "greeting" and user_input:
        name = extract_name_llm(user_input, llm)
        if name and name != "not_found":
            state["patient_name"] = name
            response = f"Thank you, {name}! What's your date of birth? (Please use MM/DD/YYYY format)"
            state["current_step"] = "collecting_dob"
        else:
            response = "I didn't catch your name clearly. Could you please tell me your full name?"
        
    # Collecting DOB
    elif current_step == "collecting_dob" and user_input:
        dob = extract_dob_llm(user_input, llm)
        if dob and dob != "invalid_format":
            state["patient_dob"] = dob
            response = "What's your phone number?"
            state["current_step"] = "collecting_phone"
        else:
            response = "Please provide your date of birth in MM/DD/YYYY format (for example: 03/15/1985)."
    
    # Collecting phone number
    elif current_step == "collecting_phone" and user_input:
        phone = extract_phone_llm(user_input, llm)
        if phone and phone != "invalid_format":
            state["patient_phone"] = phone
            response = "What's your email address?"
            state["current_step"] = "collecting_email"
        else:
            response = "Please provide your phone number (for example: (555) 123-4567)."
    
    # Collecting email
    elif current_step == "collecting_email" and user_input:
        email = extract_email_llm(user_input, llm)
        if email and email != "invalid_format":
            state["patient_email"] = email
            response = "Which doctor would you like to see? We have Dr. Smith, Dr. Johnson, and Dr. Williams available."
            state["current_step"] = "collecting_doctor"
        else:
            response = "Please provide a valid email address (for example: john@email.com)."
    
    # Collecting doctor
    elif current_step == "collecting_doctor" and user_input:
        doctor = extract_doctor_llm(user_input, llm)
        if doctor and doctor not in ["not_found", "invalid_doctor"]:
            state["preferred_doctor"] = doctor
            state["status"] = "info_collected"
            state["current_step"] = "lookup"
            response = f"Perfect! Let me look up your information for {doctor}..."
        else:
            response = "Which doctor would you like to see? Please choose from Dr. Smith, Dr. Johnson, or Dr. Williams."
    
    # Add response to messages
    if response:
        if "messages" not in state:
            state["messages"] = []
        
        state["messages"].append({
            "role": "assistant",
            "content": response
        })
    
    return state

def extract_name_llm(text: str, llm) -> str:
    """Extract name using LLM"""
    if not text:
        return "not_found"
    
    prompt = f"""Extract the person's full name from: "{text}"

ONLY return the name or "not_found". No explanations.

Examples:
"Hi I'm John Smith" → John Smith
"My name is sarah johnson" → Sarah Johnson
"Hello there" → not_found

Text: "{text}"
Answer:"""
    
    try:
        response = llm.invoke([HumanMessage(content=prompt)])
        name = response.content.strip().split('\n')[0]
        
        if name == "not_found" or len(name.split()) < 1:
            return "not_found"
        
        return name
    except:
        return "not_found"

def extract_dob_llm(text: str, llm) -> str:
    """Extract date of birth using LLM"""
    if not text:
        return "invalid_format"
    
    prompt = f"""Extract date from: "{text}"

ONLY return MM/DD/YYYY format or "invalid_format". No explanations.

Examples:
"03/15/1985" → 03/15/1985
"March 15 1985" → 03/15/1985
"tomorrow" → invalid_format

Text: "{text}"
Answer:"""
    
    try:
        response = llm.invoke([HumanMessage(content=prompt)])
        dob = response.content.strip().split('\n')[0]
        
        if dob == "invalid_format" or "/" not in dob:
            return "invalid_format"
        
        return dob
    except:
        return "invalid_format"

def extract_phone_llm(text: str, llm) -> str:
    """Extract phone number using LLM"""
    if not text:
        return "invalid_format"
    
    prompt = f"""Extract phone from: "{text}"

ONLY return (XXX) XXX-XXXX format or "invalid_format". No explanations.

Examples:
"5551234567" → (555) 123-4567
"call me" → invalid_format

Text: "{text}"
Answer:"""
    
    try:
        response = llm.invoke([HumanMessage(content=prompt)])
        phone = response.content.strip().split('\n')[0]
        
        if phone == "invalid_format" or "(" not in phone:
            return "invalid_format"
        
        return phone
    except:
        return "invalid_format"

def extract_email_llm(text: str, llm) -> str:
    """Extract email using LLM"""
    if not text:
        return "invalid_format"
    
    prompt = f"""Extract email from: "{text}"

ONLY return email or "invalid_format". No explanations.

Examples:
"john@email.com" → john@email.com
"contact me" → invalid_format

Text: "{text}"
Answer:"""
    
    try:
        response = llm.invoke([HumanMessage(content=prompt)])
        email = response.content.strip().split('\n')[0].lower()
        
        if email == "invalid_format" or "@" not in email:
            return "invalid_format"
        
        return email
    except:
        return "invalid_format"

def extract_doctor_llm(text: str, llm) -> str:
    """Extract doctor preference using LLM with improved matching"""
    if not text:
        return "not_found"
    
    # First try manual matching for reliability
    text_lower = text.strip().lower()
    
    # Remove common prefixes
    text_clean = text_lower.replace("dr.", "").replace("doctor", "").strip()
    
    # Direct name matching
    if "smith" in text_clean:
        return "Dr. Smith"
    elif "johnson" in text_clean:
        return "Dr. Johnson"
    elif "williams" in text_clean:
        return "Dr. Williams"
    
    # If manual matching fails, try LLM
    prompt = f"""Extract doctor from: "{text}"

Available doctors: Dr. Smith, Dr. Johnson, Dr. Williams

Match any variation like "smith", "dr smith", "Dr. Smith", etc.
ONLY return "Dr. [Name]" or "not_found". No explanations.

Examples:
"smith" → Dr. Smith
"dr smith" → Dr. Smith  
"johnson" → Dr. Johnson
"williams" → Dr. Williams
"any doctor" → not_found

Text: "{text}"
Answer:"""
    
    try:
        response = llm.invoke([HumanMessage(content=prompt)])
        doctor = response.content.strip().split('\n')[0]
        
        # Validate against available doctors
        valid_doctors = ["Dr. Smith", "Dr. Johnson", "Dr. Williams"]
        if doctor in valid_doctors:
            return doctor
        
        return "not_found"
    except:
        return "not_found"