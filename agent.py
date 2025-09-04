import os
import sys
import json
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
import pandas as pd
import logging
from state import AgentState

# Import your existing node modules
from node.greetingnode import GreetingNode
from node.schedulingnode import SchedulingNode
from node.calendarnode import CalendarNode
from node.confirmationnode import ConfirmationNode
from node.insurancenode import InsuranceNode
from node.lookupnode import LookupNode
from node.remindernode import ReminderNode

from utils import (
    datautils,
    emailsender,
    excelhandler,
    validators
)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class MedicalSchedulingAgent:
    def __init__(self):
        self.greeting_node = GreetingNode()
        self.scheduling_node = SchedulingNode()
        self.calendar_node = CalendarNode()
        self.confirmation_node = ConfirmationNode()
        self.insurance_node = InsuranceNode()
        self.lookup_node = LookupNode()
        self.reminder_node = ReminderNode()
        
        # Initialize utilities
        self.data_utils = datautils.DataUtils()
        self.email_sender = emailsender.EmailSender()
        self.excel_handler = excelhandler.ExcelHandler()
        self.validators = validators.DataValidators()
        
        # Initialize agent state properly
        self.agent_state = AgentState()
        self.agent_state.current_step = "greeting"
        
    def process_message(self, message: str, user_context: Dict = None) -> Dict[str, Any]:
        """Process user message and route to appropriate node"""
        try:
            # Update state with user input
            self.agent_state.user_input = message
            
            # Determine current step and route to appropriate node
            current_step = self.agent_state.current_step or "greeting"
            response = self._route_to_node(current_step, self.agent_state)
            
            return response
            
        except Exception as e:
            logger.error(f"Error processing message: {e}")
            import traceback
            traceback.print_exc()
            return self._create_error_response(str(e))
    
    def _route_to_node(self, current_step: str, state: AgentState) -> Dict[str, Any]:
        """Route to appropriate node based on current step"""
        
        try:
            if current_step == 'greeting':
                state = self.greeting_node.process(state)
                
            elif current_step == 'lookup':
                state = self.lookup_node.process(state)
                
            elif current_step == 'scheduling':
                state = self.scheduling_node.process(state)
                
            elif current_step == 'insurance':
                state = self.insurance_node.process(state)
                
            elif current_step == 'calendar':
                state = self.calendar_node.process(state)
                
            elif current_step == 'confirmation':
                state = self.confirmation_node.process(state)
                
            elif current_step == 'reminder':
                state = self.reminder_node.process(state)
                
            elif current_step == 'completed':
                return {
                    'success': True,
                    'message': "Your appointment has been successfully booked and confirmed! You'll receive reminders and intake forms via email.",
                    'current_step': 'completed',
                    'appointment_complete': True
                }
                
            else:
                return self._handle_general_query(state.user_input)
            
            # Update the agent state
            self.agent_state = state
            
            # Get the latest message from state
            latest_message = ""
            if state.messages:
                latest_message = state.messages[-1].get('content', '')
            
            return {
                'success': True,
                'message': latest_message,
                'current_step': state.current_step,
                'next_action': getattr(state, 'next_action', None),
                'appointment_complete': state.current_step == 'completed'
            }
            
        except Exception as e:
            logger.error(f"Error in node routing: {e}")
            import traceback
            traceback.print_exc()
            return self._create_error_response(str(e))
    
    def _handle_general_query(self, message: str) -> Dict[str, Any]:
        """Handle general queries that don't fit specific intents"""
        return {
            'success': True,
            'message': "I'm a medical scheduling assistant. I can help you book appointments, verify insurance, and manage your medical scheduling needs. How can I assist you today?",
            'current_step': 'greeting',
            'next_action': 'await_user_input'
        }
    
    def _create_error_response(self, error_message: str) -> Dict[str, Any]:
        """Create standardized error response"""
        return {
            'success': False,
            'message': f"I apologize, but I encountered an issue. Please try again or contact support.",
            'error': error_message,
            'current_step': self.agent_state.current_step,
            'next_action': 'retry'
        }
    
    def get_conversation_state(self) -> Dict[str, Any]:
        """Get current conversation state"""
        return {
            'current_step': self.agent_state.current_step,
            'patient_name': self.agent_state.patient_name,
            'patient_dob': self.agent_state.patient_dob,
            'appointment_date': self.agent_state.appointment_date,
            'appointment_time': self.agent_state.appointment_time,
            'preferred_doctor': self.agent_state.preferred_doctor,
            'insurance_carrier': self.agent_state.insurance_carrier,
            'appointment_id': getattr(self.agent_state, 'appointment_id', None)
        }
    
    def reset_conversation(self):
        """Reset conversation state"""
        self.agent_state = AgentState()
        self.agent_state.current_step = "greeting"
    
    def export_appointment_excel(self):
        """Export appointment to Excel for admin review"""
        try:
            if hasattr(self.agent_state, 'appointment_id') and self.agent_state.appointment_id:
                return self.data_utils.export_appointments_to_excel()
            return None
        except Exception as e:
            logger.error(f"Error exporting appointment: {e}")
            return None

def run_interactive_agent():
    """Run the agent in interactive mode"""
    agent = MedicalSchedulingAgent()
    
    print("=== Medical Scheduling Agent ===")
    print("I'll help you book a medical appointment.")
    print("Type 'quit', 'exit', or 'stop' to end the session.\n")
    
    while True:
        try:
            user_input = input("You: ").strip()
            
            if user_input.lower() in ['quit', 'exit', 'stop']:
                print("\nThank you for using the Medical Scheduling Agent. Goodbye!")
                break
                
            if not user_input:
                print("Please enter a message.")
                continue
            
            response = agent.process_message(user_input)
            print(f"\nAgent: {response['message']}")
            
            # Show current step for debugging
            if response.get('current_step'):
                print(f"(Current Step: {response['current_step']})")
            
            # Check if appointment is complete
            if response.get('appointment_complete'):
                print("\n" + "="*50)
                print("APPOINTMENT BOOKING COMPLETE!")
                
                # Show appointment summary
                state = agent.get_conversation_state()
                if state['appointment_id']:
                    print(f"Appointment ID: {state['appointment_id']}")
                    print(f"Patient: {state['patient_name']}")
                    print(f"Doctor: {state['preferred_doctor']}")
                    print(f"Date & Time: {state['appointment_date']} at {state['appointment_time']}")
                    print(f"Insurance: {state['insurance_carrier']}")
                    
                    # Export to Excel
                    excel_file = agent.export_appointment_excel()
                    if excel_file:
                        print(f"Appointment exported to: {excel_file}")
                
                print("="*50)
                
                # Ask if user wants to book another appointment
                print("\nWould you like to book another appointment? (yes/no)")
                continue_booking = input("You: ").strip().lower()
                if continue_booking in ['yes', 'y']:
                    agent.reset_conversation()
                    print("\nStarting new appointment booking...\n")
                else:
                    break
            
            print("-" * 50)
            
        except KeyboardInterrupt:
            print("\n\nSession interrupted. Goodbye!")
            break
        except Exception as e:
            print(f"\nError: {e}")
            print("Please try again.")

if __name__ == "__main__":
    # Run interactive agent instead of test messages
    run_interactive_agent()