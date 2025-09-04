# nodes/greeting_node.py
import re
from datetime import datetime
from state import AgentState
import anthropic
import os
from dotenv import load_dotenv

load_dotenv()

class GreetingNode:
    def __init__(self):
        self.client = anthropic.Anthropic(
            api_key=os.getenv("ANTHROPIC_API_KEY")
        )
    
    def process(self, state: AgentState, config=None) -> AgentState:
        """Process patient greeting and collect basic information"""
        
        user_input = getattr(state, 'user_input', '')
        patient_name = getattr(state, 'patient_name', '')
        patient_dob = getattr(state, 'patient_dob', '')
        
        # Check if we need to collect patient information
        if not patient_name or not patient_dob:
            response = self._collect_patient_info(user_input, state)
        else:
            response = "Thank you! Let me look up your information."
            state.current_step = "lookup"
        
        # Ensure messages is a list and add response
        if not hasattr(state, 'messages') or not isinstance(state.messages, list):
            state.messages = []
        state.messages.append({"role": "assistant", "content": response})
        
        return state
    
    def _collect_patient_info(self, user_input: str, state: AgentState) -> str:
        """Collect and validate patient information using Anthropic Claude"""
        
        system_prompt = f"""
        You are a medical appointment scheduling assistant. Your job is to collect patient information.
        
        Required information to collect:
        1. Full name
        2. Date of birth (MM/DD/YYYY format)
        3. Phone number
        4. Email address
        5. Preferred doctor (optional)
        6. Location/clinic preference (optional)
        
        Current state:
        - Name: {getattr(state, 'patient_name', 'Not provided')}
        - DOB: {getattr(state, 'patient_dob', 'Not provided')}
        - Phone: {getattr(state, 'patient_phone', 'Not provided')}
        - Email: {getattr(state, 'patient_email', 'Not provided')}
        
        Instructions:
        - Be friendly and professional
        - Ask for missing information one piece at a time
        - Validate date of birth format
        - If all required info is collected, confirm and proceed
        - Extract any provided information from the user's message
        """
        
        try:
            response = self.client.messages.create(
                model="claude-3-sonnet-20240229",
                max_tokens=300,
                system=system_prompt,
                messages=[
                    {"role": "user", "content": user_input}
                ]
            )
            
            ai_response = response.content[0].text
            
            # Extract information from user input
            self._extract_patient_info(user_input, state)
            
            return ai_response
            
        except Exception as e:
            print(f"Anthropic API error: {e}")
            return f"I'm sorry, I encountered an error. Could you please provide your full name and date of birth to get started?"
    
    def _extract_patient_info(self, user_input: str, state: AgentState):
        """Extract patient information from user input using regex"""
        
        # Extract potential name (assuming it's mentioned early in conversation)
        if not getattr(state, 'patient_name', ''):
            # Look for "My name is..." or "I'm..." patterns
            name_patterns = [
                r"my name is ([A-Za-z\s]+)",
                r"i'm ([A-Za-z\s]+)",
                r"this is ([A-Za-z\s]+)",
                r"name: ([A-Za-z\s]+)",
                r"^([A-Za-z\s]{2,30})$"  # Just a name by itself
            ]
            for pattern in name_patterns:
                match = re.search(pattern, user_input.lower())
                if match:
                    name = match.group(1).strip().title()
                    if len(name) > 2 and len(name.split()) >= 2:  # At least first and last name
                        state.patient_name = name
                        break
        
        # Extract date of birth
        if not getattr(state, 'patient_dob', ''):
            # Look for date patterns
            dob_patterns = [
                r"(\d{1,2}[/-]\d{1,2}[/-]\d{4})",
                r"(\d{1,2}/\d{1,2}/\d{2})",
                r"born (\d{1,2}[/-]\d{1,2}[/-]\d{4})",
                r"dob[:\s]+(\d{1,2}[/-]\d{1,2}[/-]\d{4})"
            ]
            for pattern in dob_patterns:
                match = re.search(pattern, user_input.lower())
                if match:
                    dob = match.group(1) if pattern != dob_patterns[2] else match.group(1)
                    state.patient_dob = dob
                    break
        
        # Extract phone number
        if not getattr(state, 'patient_phone', ''):
            phone_patterns = [
                r"(\d{3}[-.]?\d{3}[-.]?\d{4})",
                r"\((\d{3})\)\s*(\d{3})[-.]?(\d{4})",
                r"phone[:\s]*(\d{3}[-.]?\d{3}[-.]?\d{4})"
            ]
            for pattern in phone_patterns:
                match = re.search(pattern, user_input)
                if match:
                    if len(match.groups()) == 1:
                        state.patient_phone = match.group(1)
                    else:
                        # Format phone number from multiple groups
                        state.patient_phone = f"({match.group(1)}) {match.group(2)}-{match.group(3)}"
                    break
        
        # Extract email
        if not getattr(state, 'patient_email', ''):
            email_pattern = r"([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})"
            match = re.search(email_pattern, user_input)
            if match:
                state.patient_email = match.group(1)
        
        # Extract doctor preference
        if not getattr(state, 'preferred_doctor', ''):
            doctor_patterns = [
                r"dr\.?\s+([A-Za-z]+)",
                r"doctor\s+([A-Za-z]+)",
                r"see\s+([A-Za-z]+)",
                r"with\s+([A-Za-z]+)"
            ]
            for pattern in doctor_patterns:
                match = re.search(pattern, user_input.lower())
                if match:
                    doctor_name = match.group(1).title()
                    state.preferred_doctor = f"Dr. {doctor_name}"
                    break