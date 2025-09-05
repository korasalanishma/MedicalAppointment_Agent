import streamlit as st
import os
import base64
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

st.title("AI Medical Scheduling Agent")

# Simple database test
st.sidebar.title("Database Test")

try:
    from pymongo import MongoClient
    
    client = MongoClient("mongodb://localhost:27017/")
    db = client["medical_scheduling"]
    
    # Direct query without functions
    patient_count = db.patients.count_documents({})
    st.sidebar.success(f"Connected! Patients: {patient_count}")
    
    # Direct search test
    test_name = st.sidebar.text_input("Search patient:")
    if test_name:
        result = db.patients.find_one({"full_name": {"$regex": test_name, "$options": "i"}})
        if result:
            st.sidebar.success(f"Found: {result['full_name']}")
            st.sidebar.write(f"Returning: {result.get('is_returning_patient')}")
        else:
            st.sidebar.warning("Not found")
            
except Exception as e:
    st.sidebar.error(f"Error: {e}")

# LLM Status Check
st.sidebar.title("LLM Status")
try:
    from Config.llm_config import get_llm
    llm = get_llm()
    # Quick test
    test_response = llm.invoke("Hello")
    st.sidebar.success("LLM Connected!")
    st.sidebar.write("Model: llama-3.1-8b-instant")
except Exception as e:
    st.sidebar.error(f"LLM Error: {e}")

# Initialize agent instead of manual state
if 'agent' not in st.session_state:
    from agent import create_agent
    st.session_state.agent = create_agent()

# Get state from agent
appointment_state = st.session_state.agent.get_state()

# UPDATED: Check if forms should be displayed with PDF viewing capability
if appointment_state.get("show_forms"):
    st.subheader("📋 New Patient Intake Forms")
    st.write("Please download and complete the intake form before your appointment:")
    
    # Form download section with PDF viewing capability
    try:
        form_file_path = "new_patient_intake_form.pdf"
        
        if os.path.exists(form_file_path):
            with open(form_file_path, "rb") as pdf_file:
                pdf_data = pdf_file.read()
                
                # Create two columns for download and view buttons
                col1, col2 = st.columns(2)
                
                with col1:
                    # Download button
                    st.download_button(
                        label="📄 Download New Patient Intake Form (PDF)",
                        data=pdf_data,
                        file_name="new_patient_intake_form.pdf",
                        mime="application/pdf",
                        help="Click to download the patient intake form",
                        use_container_width=True
                    )
                
                with col2:
                    # View PDF button
                    if st.button("👁️ Click to View Form", 
                               help="Click to open and view the PDF form",
                               use_container_width=True):
                        st.session_state.show_pdf_viewer = True
                
                # Display PDF if button was clicked
                if st.session_state.get("show_pdf_viewer", False):
                    st.markdown("### Patient Intake Form")
                    pdf_base64 = base64.b64encode(pdf_data).decode('utf-8')
                    pdf_display = f'<iframe src="data:application/pdf;base64,{pdf_base64}" width="100%" height="800" type="application/pdf"></iframe>'
                    st.markdown(pdf_display, unsafe_allow_html=True)
                    
                    # Close viewer button
                    if st.button("❌ Close Form Viewer"):
                        st.session_state.show_pdf_viewer = False
                        st.rerun()
        else:
            st.error("❌ Form file not found. Please contact support.")
            st.write("Expected file: `new_patient_intake_form.pdf` in the main directory")
        
        st.info("**Instructions:**\n- Download the PDF form using the download button\n- OR click 'View Form' to open it in your browser\n- Fill it out completely\n- Bring it to your appointment or submit it 24 hours before your visit")
        
        # Form completion confirmation
        col1, col2 = st.columns(2)
        with col1:
            if st.button("✅ I've Downloaded and Will Complete the Form"):
                # Call form completion handler
                from Nodes.formdistribution import handle_form_completion
                st.session_state.agent.state = handle_form_completion(st.session_state.agent.state)
                st.success("Great! Form download confirmed. Please complete it before your appointment.")
                st.rerun()
                
    except FileNotFoundError:
        st.error("❌ Form file not found. Please contact support.")

# Display existing messages
for message in appointment_state.get("messages", []):
    with st.chat_message(message["role"]):
        st.write(message["content"])
        
        # Check if this message should trigger form display
        if (message["role"] == "assistant" and 
            "Opening Patient Intake Forms" in message["content"] and 
            appointment_state.get("show_forms")):
            
            st.write("---")  # Separator line
            
            # Form download section IN THE CHAT
            try:
                form_file_path = "new_patient_intake_form.pdf"
                
                if os.path.exists(form_file_path):
                    with open(form_file_path, "rb") as pdf_file:
                        pdf_data = pdf_file.read()
                        
                        # Create buttons in chat
                        col1, col2 = st.columns(2)
                        
                        with col1:
                            if st.download_button(
                                label="📄 Download New Patient Intake Form (PDF)",
                                data=pdf_data,
                                file_name="new_patient_intake_form.pdf",
                                mime="application/pdf",
                                key=f"download_form_{message.get('id', 'default')}",
                                help="Click to download the patient intake form"
                            ):
                                st.success("Form downloaded! Please complete it before your appointment.")
                        
                        with col2:
                            # View PDF button in chat
                            if st.button("👁️ Click to View Form", 
                                       key=f"view_form_{message.get('id', 'default')}",
                                       help="Click to open and view the PDF form"):
                                st.session_state.show_pdf_viewer_chat = True
                        
                        # Display PDF if button was clicked in chat
                        if st.session_state.get("show_pdf_viewer_chat", False):
                            st.markdown("### Patient Intake Form")
                            pdf_base64 = base64.b64encode(pdf_data).decode('utf-8')
                            pdf_display = f'<iframe src="data:application/pdf;base64,{pdf_base64}" width="100%" height="600" type="application/pdf"></iframe>'
                            st.markdown(pdf_display, unsafe_allow_html=True)
                            
                            # Close viewer button in chat
                            if st.button("❌ Close Form Viewer", key=f"close_form_{message.get('id', 'default')}"):
                                st.session_state.show_pdf_viewer_chat = False
                                st.rerun()
                
                st.info("**Instructions:**\n- Download the PDF form\n- Fill it out completely\n- Bring it to your appointment or submit it 24 hours before your visit")
                
                # Form completion button IN THE CHAT
                if st.button("✅ I've Downloaded and Will Complete the Form", 
                           key=f"complete_form_{message.get('id', 'default')}"):
                    # Call form completion handler
                    from Nodes.formdistribution import handle_form_completion
                    st.session_state.agent.state = handle_form_completion(st.session_state.agent.state)
                    st.success("Great! Form download confirmed. Please complete it before your appointment.")
                    st.rerun()
                    
            except FileNotFoundError:
                st.error("❌ Form file not found. Please contact support.")

# Show initial greeting if no messages
if not appointment_state.get("messages"):
    initial_greeting = "Hello! I'm here to help you schedule your medical appointment. What's your full name?"
    # Update agent state directly
    st.session_state.agent.state["messages"] = [{
        "role": "assistant",
        "content": initial_greeting
    }]
    with st.chat_message("assistant"):
        st.write(initial_greeting)

# User input
if prompt := st.chat_input("Type your message here..."):
    # Add user message to chat history FIRST
    st.session_state.agent.state["messages"].append({
        "role": "user",
        "content": prompt
    })
    
    # Display user message
    with st.chat_message("user"):
        st.write(prompt)
    
    # Use agent to process input
    result = st.session_state.agent.process_user_input(prompt)
    
    # Handle agent response
    if result["success"]:
        # Display assistant response
        with st.chat_message("assistant"):
            st.write(result["response"])
    else:
        # Handle error
        st.sidebar.error(f"Agent Error: {result.get('error', 'Unknown error')}")
        with st.chat_message("assistant"):
            st.write(result["response"])
    
    st.rerun()

# Debug panel in sidebar
st.sidebar.title("Debug Info")
current_step = appointment_state.get("current_step", "greeting")
st.sidebar.write(f"Current step: {current_step}")
st.sidebar.write(f"Status: {appointment_state.get('status', 'N/A')}")

# Show collected info
if appointment_state.get("patient_name"):
    st.sidebar.write(f"Name: {appointment_state['patient_name']}")
if appointment_state.get("patient_dob"):
    st.sidebar.write(f"DOB: {appointment_state['patient_dob']}")
if appointment_state.get("patient_phone"):
    st.sidebar.write(f"Phone: {appointment_state['patient_phone']}")
if appointment_state.get("patient_email"):
    st.sidebar.write(f"Email: {appointment_state['patient_email']}")
if appointment_state.get("preferred_doctor"):
    st.sidebar.write(f"Doctor: {appointment_state['preferred_doctor']}")

# Additional demo sections in sidebar
st.sidebar.title("Demo Features")

# Show form distribution status
if appointment_state.get("forms_sent"):
    st.sidebar.success("✅ Forms Sent")
elif appointment_state.get("forms_completed"):
    st.sidebar.success("✅ Forms Completed")
elif appointment_state.get("show_forms"):
    st.sidebar.info("📋 Forms Ready for Download")

# Show reminder status
if appointment_state.get("reminders_scheduled"):
    st.sidebar.success("🔔 Reminders Scheduled")

# Show calendar integration status
if appointment_state.get("calendar_synced"):
    st.sidebar.success("📅 Calendar Synced")

# Update reset button to use agent
if st.sidebar.button("Reset Conversation"):
    st.session_state.agent.reset_conversation()
    # Reset PDF viewer states
    if 'show_pdf_viewer' in st.session_state:
        del st.session_state.show_pdf_viewer
    if 'show_pdf_viewer_chat' in st.session_state:
        del st.session_state.show_pdf_viewer_chat
    st.rerun()

# Add patient summary section
st.sidebar.title("Patient Summary")
if appointment_state.get("patient_name"):
    summary = st.session_state.agent.get_patient_summary()
    
    st.sidebar.write("**Patient Info:**")
    for key, value in summary.items():
        if value and key != "status" and key != "insurance":
            st.sidebar.write(f"{key.title()}: {value}")
    
    if summary.get("insurance"):
        st.sidebar.write("**Insurance:**")
        for key, value in summary["insurance"].items():
            if value:
                st.sidebar.write(f"{key.replace('_', ' ').title()}: {value}")

# Add workflow progress indicator
st.sidebar.title("Progress")
progress_steps = [
    ("greeting", "Patient Info"),
    ("lookup", "Patient Lookup"), 
    ("scheduling", "Scheduling"),
    ("insurance", "Insurance"),
    ("confirming_appointment", "Confirmation"),
    ("form_distribution", "Forms"),
    ("reminder_setup", "Reminders"),
    ("calendly_integration", "Calendar")
]

completed_steps = appointment_state.get("workflow_steps_completed", [])
for step, label in progress_steps:
    if step in completed_steps:
        st.sidebar.success(f"✅ {label}")
    elif step == current_step:
        st.sidebar.info(f"🔄 {label}")
    else:
        st.sidebar.write(f"⏳ {label}")