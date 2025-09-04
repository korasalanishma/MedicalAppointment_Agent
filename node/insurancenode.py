# nodes/insurance_node.py
import re
from state import AgentState
import anthropic
import os
from dotenv import load_dotenv

load_dotenv()

class InsuranceNode:
    def __init__(self):
        self.client = anthropic.Anthropic(
            api_key=os.getenv("ANTHROPIC_API_KEY")
        )
        self.common_carriers = [
            "Blue Cross Blue Shield", "Aetna", "UnitedHealth", "Cigna", 
            "Humana", "Kaiser Permanente", "Anthem", "Molina Healthcare",
            "WellCare", "Centene", "Medicare", "Medicaid"
        ]
    
    def process(self, state: AgentState, config=None) -> AgentState:
        """Collect insurance information from patient"""
        
        user_input = getattr(state, 'user_input', '')
        
        # Check if we have all required insurance info
        missing_info = self._get_missing_insurance_info(state)
        
        if missing_info:
            # Extract any insurance info from current input
            self._extract_insurance_info(user_input, state)
            
            # Generate response asking for missing info
            response = self._generate_insurance_response(missing_info, state)
            
            # Ensure messages is a list
            if not hasattr(state, 'messages') or not isinstance(state.messages, list):
                state.messages = []
            state.messages.append({"role": "assistant", "content": response})
        else:
            # All insurance info collected, move to next step
            state.current_step = "calendar"
            response = "Perfect! I have all your insurance information. Let me book your appointment now."
            
            if not hasattr(state, 'messages') or not isinstance(state.messages, list):
                state.messages = []
            state.messages.append({"role": "assistant", "content": response})
        
        return state
    
    def _get_missing_insurance_info(self, state: AgentState):
        """Check what insurance information is still missing"""
        missing = []
        
        if not getattr(state, 'insurance_carrier', ''):
            missing.append("insurance_carrier")
        if not getattr(state, 'member_id', ''):
            missing.append("member_id")
        # Group number is optional for now
        
        return missing
    
    def _extract_insurance_info(self, user_input: str, state: AgentState):
        """Extract insurance information from user input"""
        
        # Extract insurance carrier
        if not getattr(state, 'insurance_carrier', ''):
            carrier = self._extract_insurance_carrier(user_input)
            if carrier:
                state.insurance_carrier = carrier
        
        # Extract member ID
        if not getattr(state, 'member_id', ''):
            member_id = self._extract_member_id(user_input)
            if member_id:
                state.member_id = member_id
        
        # Extract group number
        if not getattr(state, 'group_number', ''):
            group_number = self._extract_group_number(user_input)
            if group_number:
                state.group_number = group_number
    
    def _extract_insurance_carrier(self, user_input: str):
        """Extract insurance carrier name from user input"""
        user_input_lower = user_input.lower()
        
        # Check for common carriers
        for carrier in self.common_carriers:
            if carrier.lower() in user_input_lower:
                return carrier
        
        # Look for insurance company patterns
        insurance_patterns = [
            r"insurance[:\s]+([A-Za-z\s]+)",
            r"carrier[:\s]+([A-Za-z\s]+)",
            r"covered by[:\s]+([A-Za-z\s]+)",
            r"have[:\s]+([A-Za-z\s]+)\s+insurance",
            r"^([A-Za-z\s]{5,30})$"  # Just company name
        ]
        
        for pattern in insurance_patterns:
            match = re.search(pattern, user_input_lower)
            if match:
                carrier_name = match.group(1).strip().title()
                if len(carrier_name) > 2:  # Avoid single letters
                    return carrier_name
        
        return None
    
    def _extract_member_id(self, user_input: str):
        """Extract member ID from user input"""
        # Look for various member ID patterns
        member_patterns = [
            r"member[:\s]+id[:\s]*([A-Za-z0-9]+)",
            r"member[:\s]+number[:\s]*([A-Za-z0-9]+)",
            r"id[:\s]*([A-Za-z0-9]{6,15})",
            r"member[:\s]*([A-Za-z0-9]{6,15})",
            r"policy[:\s]+number[:\s]*([A-Za-z0-9]+)",
            r"subscriber[:\s]+id[:\s]*([A-Za-z0-9]+)",
            r"^([A-Za-z0-9]{6,15})$"  # Just the ID
        ]
        
        for pattern in member_patterns:
            match = re.search(pattern, user_input.lower())
            if match:
                member_id = match.group(1).upper()
                if 6 <= len(member_id) <= 15:  # Reasonable length for member ID
                    return member_id
        
        return None
    
    def _extract_group_number(self, user_input: str):
        """Extract group number from user input"""
        # Look for group number patterns
        group_patterns = [
            r"group[:\s]+number[:\s]*([A-Za-z0-9]+)",
            r"group[:\s]*([A-Za-z0-9]{3,12})",
            r"employer[:\s]+group[:\s]*([A-Za-z0-9]+)",
            r"plan[:\s]+number[:\s]*([A-Za-z0-9]+)"
        ]
        
        for pattern in group_patterns:
            match = re.search(pattern, user_input.lower())
            if match:
                group_num = match.group(1).upper()
                if 3 <= len(group_num) <= 12:  # Reasonable length for group number
                    return group_num
        
        return None
    
    def _generate_insurance_response(self, missing_info: list, state: AgentState):
        """Generate appropriate response based on missing insurance information using Anthropic"""
        
        # Current insurance info
        current_info = {
            "carrier": getattr(state, 'insurance_carrier', 'Not provided'),
            "member_id": getattr(state, 'member_id', 'Not provided'),
            "group_number": getattr(state, 'group_number', 'Not provided')
        }
        
        system_prompt = f"""
        You are a medical receptionist collecting insurance information. Be professional and helpful.
        
        Current insurance information collected:
        - Insurance Carrier: {current_info['carrier']}
        - Member ID: {current_info['member_id']}
        - Group Number: {current_info['group_number']}
        
        Missing information: {', '.join(missing_info)}
        
        Instructions:
        - Ask for missing information politely
        - Provide examples if helpful (e.g., "Your member ID is usually 8-12 digits")
        - If carrier is missing, mention common insurances: Blue Cross, Aetna, UnitedHealth, Cigna
        - Keep response concise and clear
        - Don't ask for all missing info at once - prioritize insurance carrier first
        """
        
        try:
            response = self.client.messages.create(
                model="claude-3-sonnet-20240229",
                max_tokens=200,
                system=system_prompt,
                messages=[
                    {"role": "user", "content": "I need to collect insurance information"}
                ]
            )
            
            return response.content[0].text
            
        except Exception as e:
            print(f"Anthropic API error: {e}")
            # Fallback response if AI fails
            if "insurance_carrier" in missing_info:
                return "I need to collect your insurance information. What is your insurance carrier? (e.g., Blue Cross Blue Shield, Aetna, UnitedHealth, etc.)"
            elif "member_id" in missing_info:
                return f"Great! You have {current_info['carrier']}. Now I need your Member ID. This is usually an 8-12 digit number on your insurance card."
            elif "group_number" in missing_info:
                return "Finally, I need your Group Number. This is typically found on your insurance card, often labeled as 'Group' or 'Grp'."
            else:
                return "I need some additional insurance information from you."
    
    def _validate_insurance_info(self, state: AgentState):
        """Validate collected insurance information"""
        validation_results = {
            "carrier_valid": bool(getattr(state, 'insurance_carrier', '')),
            "member_id_valid": self._validate_member_id(getattr(state, 'member_id', '')),
            "group_number_valid": self._validate_group_number(getattr(state, 'group_number', ''))
        }
        
        return validation_results
    
    def _validate_member_id(self, member_id: str):
        """Validate member ID format"""
        if not member_id:
            return False
        
        # Basic validation - alphanumeric, reasonable length
        if re.match(r'^[A-Za-z0-9]{6,15}$', member_id):
            return True
        return False
    
    def _validate_group_number(self, group_number: str):
        """Validate group number format"""
        if not group_number:
            return False
        
        # Basic validation - alphanumeric, reasonable length
        if re.match(r'^[A-Za-z0-9]{3,12}$', group_number):
            return True
        return False
    
    def _format_insurance_summary(self, state: AgentState):
        """Format insurance information summary"""
        return f"""
Insurance Information Collected:
• Carrier: {getattr(state, 'insurance_carrier', 'N/A')}
• Member ID: {getattr(state, 'member_id', 'N/A')}
• Group Number: {getattr(state, 'group_number', 'N/A')}
        """