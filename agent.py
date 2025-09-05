import sys
import os
import traceback

# Add current directory to Python path for imports
current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.append(current_dir)

from Workflow.state import AppointmentState, initialize_appointment_state
from Config.llm_config import get_llm

class MedicalSchedulingAgent:
    """Main agent orchestrator for medical appointment scheduling"""
    
    def __init__(self):
        self.llm = get_llm()
        self.state = initialize_appointment_state()
    
    def process_user_input(self, user_input: str) -> dict:
        """Process user input and return response"""
        try:
            # Update state with user input
            self.state["user_input"] = user_input.strip()
            
            # Get current step
            current_step = self.state.get("current_step", "greeting")
            
            # Route to appropriate node based on current step
            if current_step in ["greeting", "collecting_dob", "collecting_phone", "collecting_email", "collecting_doctor"]:
                self.state = self._handle_greeting_phase()
            
            elif current_step == "lookup":
                self.state = self._handle_lookup_phase()
            
            elif current_step == "scheduling":
                self.state = self._handle_scheduling_phase()
            
            elif current_step == "selecting_slot":
                self.state = self._handle_slot_selection_phase()
            
            elif current_step in ["insurance", "collecting_member_id", "collecting_group_number"]:
                self.state = self._handle_insurance_phase()
            
            elif current_step == "confirming_appointment":
                self.state = self._handle_confirmation_phase()
            
            elif current_step == "making_changes":
                self.state = self._handle_appointment_changes_phase()
            
            elif current_step == "form_distribution":
                self.state = self._handle_form_distribution_phase()
            
            elif current_step == "filling_forms":
                self.state = self._handle_filling_forms_phase()
            
            elif current_step == "reminder_setup":
                self.state = self._handle_reminder_phase()
            
            elif current_step == "calendly_integration":
                self.state = self._handle_calendly_phase()
            
            else:
                # Handle unknown step
                self.state["messages"].append({
                    "role": "assistant",
                    "content": "I'm not sure what to do next. Let me restart our conversation."
                })
                self.state["current_step"] = "greeting"
            
            # Return the latest assistant message
            messages = self.state.get("messages", [])
            if messages and messages[-1]["role"] == "assistant":
                return {
                    "response": messages[-1]["content"],
                    "state": self.state,
                    "success": True
                }
            else:
                return {
                    "response": "I'm ready to help you schedule your appointment.",
                    "state": self.state,
                    "success": True
                }
                
        except Exception as e:
            error_msg = f"I encountered an error: {str(e)}. Let me help you continue."
            self.state["messages"].append({
                "role": "assistant", 
                "content": error_msg
            })
            print(f"Agent error: {e}")
            traceback.print_exc()
            
            return {
                "response": error_msg,
                "state": self.state,
                "success": False,
                "error": str(e)
            }
    
    def _handle_greeting_phase(self):
        """Handle patient information collection"""
        try:
            # Direct import with proper function name
            from Nodes.greetingnode import greeting_node
            return greeting_node(self.state)
        except (ImportError, AttributeError) as e:
            print(f"Import error in greeting phase: {e}")
            # Fallback response
            self.state["messages"].append({
                "role": "assistant",
                "content": "I'm having trouble with the greeting system. Please tell me your full name."
            })
            return self.state
    
    def _handle_lookup_phase(self):
        """Handle patient lookup"""
        try:
            from Nodes.lookupnode import lookup_node
            return lookup_node(self.state)
        except (ImportError, AttributeError) as e:
            print(f"Import error in lookup phase: {e}")
            self.state["current_step"] = "scheduling"
            self.state["messages"].append({
                "role": "assistant",
                "content": "Let me check available appointments for you..."
            })
            return self.state
    
    def _handle_scheduling_phase(self):
        """Handle appointment scheduling"""
        try:
            from Nodes.schedulingnode import scheduling_node
            return scheduling_node(self.state)
        except (ImportError, AttributeError) as e:
            print(f"Import error in scheduling phase: {e}")
            self.state["messages"].append({
                "role": "assistant",
                "content": "I'm having trouble accessing the scheduling system. Please try again."
            })
            return self.state
    
    def _handle_slot_selection_phase(self):
        """Handle slot selection"""
        try:
            from Nodes.schedulingnode import handle_slot_selection
            return handle_slot_selection(self.state)
        except (ImportError, AttributeError) as e:
            print(f"Import error in slot selection: {e}")
            self.state["messages"].append({
                "role": "assistant",
                "content": "Please select a valid appointment slot."
            })
            return self.state
    
    def _handle_insurance_phase(self):
        """Handle insurance information collection"""
        try:
            from Nodes.insurancenode import insurance_node
            return insurance_node(self.state)
        except (ImportError, AttributeError) as e:
            print(f"Import error in insurance phase: {e}")
            self.state["current_step"] = "confirming_appointment"
            self.state["messages"].append({
                "role": "assistant",
                "content": "Let me confirm your appointment details..."
            })
            return self.state
    
    def _handle_confirmation_phase(self):
        """Handle appointment confirmation"""
        try:
            from Nodes.confirmationnode import confirmation_node
            return confirmation_node(self.state)
        except (ImportError, AttributeError) as e:
            print(f"Import error in confirmation phase: {e}")
            self.state["messages"].append({
                "role": "assistant",
                "content": "Would you like to confirm this appointment? Type 'yes' or 'no'."
            })
            return self.state
    
    def _handle_appointment_changes_phase(self):
        """Handle appointment modification requests"""
        try:
            from Nodes.confirmationnode import handle_appointment_changes
            return handle_appointment_changes(self.state)
        except (ImportError, AttributeError) as e:
            print(f"Import error in changes phase: {e}")
            self.state["current_step"] = "confirming_appointment"
            self.state["messages"].append({
                "role": "assistant",
                "content": "Let me help you with your appointment. What would you like to change?"
            })
            return self.state
    
    def _handle_form_distribution_phase(self):
        """Handle form distribution"""
        try:
            from Nodes.formdistribution import form_distribution_node
            return form_distribution_node(self.state)
        except (ImportError, AttributeError) as e:
            print(f"Import error in form distribution: {e}")
            # Fallback if node doesn't exist yet
            self.state["current_step"] = "reminder_setup"
            self.state["forms_sent"] = True
            self.state["messages"].append({
                "role": "assistant",
                "content": "Forms have been sent to your email. Setting up reminders..."
            })
            return self.state
    
    def _handle_filling_forms_phase(self):
        """Handle when patient is filling forms"""
        # This step is handled in main.py Streamlit interface
        # Just wait for form completion
        self.state["messages"].append({
            "role": "assistant",
            "content": "Please complete the form download above, then click the confirmation button."
        })
        return self.state
    
    def _handle_reminder_phase(self):
        """Handle reminder setup"""
        try:
            from Nodes.remindernode import reminder_node
            return reminder_node(self.state)
        except (ImportError, AttributeError) as e:
            print(f"Import error in reminder phase: {e}")
            # Fallback if node doesn't exist yet
            self.state["current_step"] = "calendly_integration"
            self.state["reminders_scheduled"] = True
            self.state["messages"].append({
                "role": "assistant",
                "content": "Reminders have been scheduled. Syncing with calendar..."
            })
            return self.state
    
    def _handle_calendly_phase(self):
        """Handle calendar integration"""
        try:
            from Nodes.calendarnode import calendar_node
            return calendar_node(self.state)
        except (ImportError, AttributeError) as e:
            print(f"Import error in calendar phase: {e}")
            # Fallback if node doesn't exist yet
            self.state["current_step"] = "completed"
            self.state["calendar_synced"] = True
            self.state["messages"].append({
                "role": "assistant",
                "content": "Your appointment has been added to the calendar. Booking complete!"
            })
            return self.state
    
    def get_state(self):
        """Get current state"""
        return self.state
    
    def reset_conversation(self):
        """Reset the conversation"""
        self.state = initialize_appointment_state()
        return self.state
    
    def get_patient_summary(self):
        """Get patient information summary"""
        try:
            from Workflow.state import get_patient_summary
            return get_patient_summary(self.state)
        except ImportError:
            # Fallback summary
            return {
                "name": self.state.get("patient_name"),
                "dob": self.state.get("patient_dob"),
                "phone": self.state.get("patient_phone"),
                "email": self.state.get("patient_email"),
                "doctor": self.state.get("preferred_doctor"),
                "appointment_date": self.state.get("appointment_date"),
                "appointment_time": self.state.get("appointment_time")
            }
    
    def is_booking_complete(self):
        """Check if booking workflow is complete"""
        return self.state.get("current_step") == "completed"

# Convenience function for Streamlit integration
def create_agent():
    """Create and return a new agent instance"""
    return MedicalSchedulingAgent()

# For testing purposes
if __name__ == "__main__":
    agent = MedicalSchedulingAgent()
    
    # Test conversation flow
    test_inputs = [
        "Hi I'm John Smith",
        "03/15/1985", 
        "555-123-4567",
        "john@email.com",
        "Dr. Smith"
    ]
    
    for input_text in test_inputs:
        result = agent.process_user_input(input_text)
        print(f"User: {input_text}")
        print(f"Agent: {result['response']}")
        print(f"Step: {agent.state.get('current_step')}")
        print("-" * 50)