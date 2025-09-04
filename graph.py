# graph.py
from graph import StateGraph, END
from state import AgentState
from node.greetingnode import GreetingNode
from node.lookupnode import LookupNode  
from node.schedulingnode import SchedulingNode
from node.calendarnode import CalendarNode
from node.insurancenode import InsuranceNode
from node.confirmationnode import ConfirmationNode

class MedicalSchedulingAgent:
    def __init__(self):
        self.greeting_node = GreetingNode()
        self.lookup_node = LookupNode()
        self.scheduling_node = SchedulingNode()
        self.insurance_node = InsuranceNode()
        self.confirmation_node = ConfirmationNode()
        
        # Build the graph
        self.workflow = self._build_graph()
        self.app = self.workflow.compile()
    
    def _build_graph(self):
        workflow = StateGraph(AgentState)
        
        # Add nodes
        workflow.add_node("greeting", self.greeting_node.process)
        workflow.add_node("lookup", self.lookup_node.process)
        workflow.add_node("scheduling", self.scheduling_node.process)
        workflow.add_node("insurance", self.insurance_node.process)
        workflow.add_node("confirmation", self.confirmation_node.process)
        
        # Define edges (flow between nodes)
        workflow.set_entry_point("greeting")
        workflow.add_edge("greeting", "lookup")
        workflow.add_edge("lookup", "scheduling")
        workflow.add_edge("scheduling", "insurance")
        workflow.add_edge("insurance", "confirmation")
        workflow.add_edge("confirmation", END)
        
        return workflow
    
    def process_message(self, user_input: str, current_state: AgentState = None):
        """Process user input through the agent workflow"""
        if current_state is None:
            current_state = AgentState(
                messages=[],
                current_step="greeting",
                user_input=user_input,
                patient_name=None,
                patient_dob=None,
                patient_phone=None,
                patient_email=None,
                is_existing_patient=None,
                patient_id=None,
                preferred_doctor=None,
                doctor_id=None,
                appointment_date=None,
                appointment_time=None,
                appointment_duration=None,
                location=None,
                insurance_carrier=None,
                member_id=None,
                group_number=None,
                available_slots=None,
                doctors_list=None,
                appointment_confirmed=None,
                confirmation_details=None,
                errors=[],
                retry_count=0,
                next_action=None
            )
        
        current_state["user_input"] = user_input
        current_state["messages"].append({"role": "user", "content": user_input})
        
        # Run through the workflow
        result = self.app.invoke(current_state)
        return result
    
    def get_response(self, state: AgentState) -> str:
        """Extract the latest agent response from state"""
        if state["messages"]:
            for message in reversed(state["messages"]):
                if message["role"] == "assistant":
                    return message["content"]
        return "I'm here to help you schedule your appointment. How can I assist you today?"