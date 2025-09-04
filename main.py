import streamlit as st
import pandas as pd
from datetime import datetime, timedelta, date
import json
from typing import Dict, List, Any
import plotly.express as px
import plotly.graph_objects as go

# Import your agent and tools
try:
    from agent import MedicalSchedulingAgent
    from tools import MedicalSchedulingTools
except ImportError:
    st.error("Please ensure agent.py and tools.py are in the same directory")
    st.stop()

# Page configuration
st.set_page_config(
    page_title="Medical Scheduling Assistant",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize session state
if 'agent' not in st.session_state:
    st.session_state.agent = MedicalSchedulingAgent()
    st.session_state.tools = MedicalSchedulingTools()
    st.session_state.chat_history = []
    st.session_state.current_appointment = {}

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .chat-message {
        padding: 1rem;
        margin: 0.5rem 0;
        border-radius: 10px;
    }
    .user-message {
        background-color: #e3f2fd;
        border-left: 4px solid #2196f3;
    }
    .agent-message {
        background-color: #f3e5f5;
        border-left: 4px solid #9c27b0;
    }
    .success-message {
        background-color: #e8f5e8;
        border-left: 4px solid #4caf50;
        padding: 1rem;
        margin: 1rem 0;
        border-radius: 5px;
    }
    .error-message {
        background-color: #ffebee;
        border-left: 4px solid #f44336;
        padding: 1rem;
        margin: 1rem 0;
        border-radius: 5px;
    }
</style>
""", unsafe_allow_html=True)

# Main header
st.markdown('<h1 class="main-header">🏥 Medical Scheduling Assistant</h1>', unsafe_allow_html=True)

# Sidebar
with st.sidebar:
    st.header("Navigation")
    page = st.selectbox("Choose a page", [
        "Chat Assistant", 
        "Book Appointment", 
        "View Appointments", 
        "Patient Lookup", 
        "Doctor Schedule",
        "Dashboard"
    ])
    
    st.markdown("---")
    st.header("Quick Actions")
    if st.button("🔄 Reset Chat"):
        st.session_state.agent.reset_conversation()
        st.session_state.chat_history = []
        st.success("Chat reset!")
        st.rerun()
    
    if st.button("📊 System Stats"):
        stats = st.session_state.tools.get_statistics()
        st.json(stats)

# Chat Assistant Page
if page == "Chat Assistant":
    st.header("💬 Chat with Medical Assistant")
    
    # Chat history
    chat_container = st.container()
    
    with chat_container:
        for message in st.session_state.chat_history:
            if message['type'] == 'user':
                st.markdown(f'<div class="chat-message user-message"><strong>You:</strong> {message["content"]}</div>', unsafe_allow_html=True)
            else:
                st.markdown(f'<div class="chat-message agent-message"><strong>Assistant:</strong> {message["content"]}</div>', unsafe_allow_html=True)
    
    # Chat input
    user_input = st.text_input("Type your message here...", key="chat_input")
    col1, col2 = st.columns([1, 6])
    
    with col1:
        send_button = st.button("Send", type="primary")
    
    if send_button and user_input:
        # Add user message to history
        st.session_state.chat_history.append({
            'type': 'user',
            'content': user_input,
            'timestamp': datetime.now()
        })
        
        # Process message with agent
        response = st.session_state.agent.process_message(user_input)
        
        # Add agent response to history
        st.session_state.chat_history.append({
            'type': 'agent',
            'content': response['message'],
            'timestamp': datetime.now()
        })
        
        # Handle special actions
        if response.get('next_action') == 'show_booking_form':
            st.session_state.show_booking_form = True
        
        st.rerun()

# Book Appointment Page
elif page == "Book Appointment":
    st.header("📅 Book New Appointment")
    
    # Load data
    patients = st.session_state.tools.load_patients_data()
    doctors = st.session_state.tools.load_doctors_data()
    
    if not patients or not doctors:
        st.error("No")