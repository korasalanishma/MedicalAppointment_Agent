# nodes/scheduling_node.py
import pandas as pd
from datetime import datetime, timedelta
from state import AgentState
from connection import get_database
import os
import re

class SchedulingNode:
    def __init__(self):
        self.db = get_database()
        self.doctors_collection = self.db.doctors
        self.appointments_collection = self.db.appointments
    
    def process(self, state: AgentState, config=None) -> AgentState:
        """Handle appointment scheduling logic"""
        
        user_input = getattr(state, 'user_input', '')
        doctor_id = getattr(state, 'doctor_id', '')
        appointment_date = getattr(state, 'appointment_date', '')
        appointment_time = getattr(state, 'appointment_time', '')
        
        # Debug: Log the current input and state
        print(f"DEBUG - User input: '{user_input}'")
        print(f"DEBUG - Doctor ID: '{doctor_id}'")
        print(f"DEBUG - Date: '{appointment_date}', Time: '{appointment_time}'")
        
        # Check if doctor is selected
        if not doctor_id:
            doctor_selection = self._handle_doctor_selection(user_input, state)
            if doctor_selection:
                if not hasattr(state, 'messages') or not isinstance(state.messages, list):
                    state.messages = []
                state.messages.append({"role": "assistant", "content": doctor_selection})
                return state
        
        # Check if date/time is selected
        if not appointment_date or not appointment_time:
            scheduling_response = self._handle_datetime_selection(user_input, state)
            
            if not hasattr(state, 'messages') or not isinstance(state.messages, list):
                state.messages = []
            state.messages.append({"role": "assistant", "content": scheduling_response})
            return state
        
        # If we have all scheduling info, move to next step
        if doctor_id and appointment_date and appointment_time:
            state.current_step = "insurance"
            response = "Perfect! Your appointment is scheduled. Now I need to collect your insurance information."
            
            if not hasattr(state, 'messages') or not isinstance(state.messages, list):
                state.messages = []
            state.messages.append({"role": "assistant", "content": response})
        
        return state
    
    def _handle_doctor_selection(self, user_input: str, state: AgentState):
        """Handle doctor selection from user input"""
        
        # Extract doctor name from input
        doctor_name = self._extract_doctor_name(user_input)
        doctors_list = getattr(state, 'doctors_list', [])
        
        print(f"DEBUG - Extracted doctor name: '{doctor_name}'")
        print(f"DEBUG - Available doctors: {[doc.get('doctor', doc.get('name', 'Unknown')) for doc in doctors_list[:3]]}")
        
        if doctor_name:
            # Find doctor in database
            doctor = self._find_doctor_by_name(doctor_name, doctors_list)
            
            if doctor:
                state.doctor_id = str(doctor["_id"])
                state.preferred_doctor = doctor.get("doctor", doctor.get("name", doctor_name))
                
                print(f"DEBUG - Found doctor: {state.preferred_doctor}")
                
                # Get available slots for this doctor
                available_slots = self._get_available_slots(doctor.get("doctor", doctor.get("name", doctor_name)))
                state.available_slots = available_slots
                
                if available_slots:
                    slots_text = self._format_available_slots(available_slots)
                    return f"Great! I found {state.preferred_doctor}. Here are the available appointment times:\n\n{slots_text}\n\nWhich date and time works best for you?"
                else:
                    return f"I found {state.preferred_doctor}, but they don't have any available slots in the next 2 weeks. Would you like to see another doctor?"
            else:
                # Clean up the available doctors list to remove duplicates
                available_doctors = list(set([doc.get("doctor", doc.get("name", "Unknown")) for doc in doctors_list]))
                available_doctors = [doc for doc in available_doctors if doc != "Unknown"][:5]  # Show only first 5 unique doctors
                
                return f"I couldn't find a doctor named '{doctor_name}'. Our available doctors are: {', '.join(available_doctors)}. Please select one of these doctors."
        else:
            return "Please tell me which doctor you'd like to see from the list I provided."
    
    def _handle_datetime_selection(self, user_input: str, state: AgentState):
        """Handle date and time selection"""
        
        # Extract date and time from user input
        selected_date = self._extract_date(user_input)
        selected_time = self._extract_time(user_input)
        available_slots = getattr(state, 'available_slots', [])
        preferred_doctor = getattr(state, 'preferred_doctor', 'the doctor')
        appointment_duration = getattr(state, 'appointment_duration', 30)
        
        print(f"DEBUG - Extracted date: '{selected_date}', time: '{selected_time}'")
        
        if selected_date and selected_time:
            # Validate the slot is available
            if self._validate_slot_availability(selected_date, selected_time, available_slots):
                state.appointment_date = selected_date
                state.appointment_time = selected_time
                return f"Perfect! I've scheduled your appointment with {preferred_doctor} on {selected_date} at {selected_time} for {appointment_duration} minutes."
            else:
                return "That time slot is not available. Please choose from the available times I showed you earlier."
        
        elif selected_date:
            # Show available times for selected date
            times_for_date = self._get_times_for_date(selected_date, available_slots)
            if times_for_date:
                times_text = ", ".join(times_for_date)
                return f"Great! For {selected_date}, these times are available: {times_text}. What time would you prefer?"
            else:
                return f"Sorry, {selected_date} doesn't have any available slots. Please choose another date from the list."
        
        else:
            # Show available slots again
            if available_slots:
                slots_text = self._format_available_slots(available_slots)
                return f"Please select a date and time from these available options:\n\n{slots_text}"
            else:
                return "Let me refresh the available appointment times for you."
    
    def _extract_doctor_name(self, user_input: str):
        """Extract doctor name from user input with improved patterns"""
        patterns = [
            r"dr\.?\s+([a-zA-Z]+)",                    # "Dr. Smith"
            r"doctor\s+([a-zA-Z]+)",                   # "doctor Smith"
            r"i(?:'d|\s+would)\s+like\s+to\s+see\s+(?:dr\.?\s+)?([a-zA-Z]+)",  # "I'd like to see Dr. Smith"
            r"see\s+(?:dr\.?\s+)?([a-zA-Z]+)",         # "see Dr. Smith" or "see Smith"
            r"want\s+(?:dr\.?\s+)?([a-zA-Z]+)",        # "want Dr. Smith"
            r"book\s+with\s+(?:dr\.?\s+)?([a-zA-Z]+)", # "book with Dr. Smith"
            r"appointment\s+with\s+(?:dr\.?\s+)?([a-zA-Z]+)", # "appointment with Dr. Smith"
            r"^([a-zA-Z]+)$"                           # Just a name like "Smith"
        ]
        
        for pattern in patterns:
            match = re.search(pattern, user_input.lower())
            if match:
                doctor_name = match.group(1).title()
                print(f"DEBUG - Pattern matched: '{pattern}' -> '{doctor_name}'")
                return doctor_name
        
        # Try to find any doctor name mentioned in the input
        user_words = user_input.lower().split()
        common_doctor_names = ['smith', 'johnson', 'williams', 'brown', 'jones', 'garcia', 'miller', 'davis', 'rodriguez', 'martinez']
        
        for word in user_words:
            word_clean = re.sub(r'[^\w]', '', word)  # Remove punctuation
            if word_clean in common_doctor_names:
                return word_clean.title()
        
        return None
    
    def _extract_date(self, user_input: str):
        """Extract date from user input"""
        date_patterns = [
            r"(\d{1,2}[/-]\d{1,2}[/-]\d{4})",          # MM/DD/YYYY or MM-DD-YYYY
            r"(\d{1,2}/\d{1,2})",                       # MM/DD
            r"(monday|tuesday|wednesday|thursday|friday|saturday|sunday)",  # Day names
            r"(tomorrow)",                               # Tomorrow
            r"(today)",                                 # Today (though not recommended)
            r"(next\s+week)",                          # Next week
            r"(\d{1,2}(?:st|nd|rd|th)?)",              # 15th, 2nd, etc.
        ]
        
        for pattern in date_patterns:
            match = re.search(pattern, user_input.lower())
            if match:
                date_str = match.group(1)
                converted_date = self._convert_to_date(date_str)
                print(f"DEBUG - Date pattern matched: '{date_str}' -> '{converted_date}'")
                return converted_date
        return None
    
    def _extract_time(self, user_input: str):
        """Extract time from user input"""
        time_patterns = [
            r"(\d{1,2}:\d{2}\s*(?:am|pm))",            # 10:30 AM
            r"(\d{1,2}\s*(?:am|pm))",                  # 10 AM
            r"(\d{1,2}:\d{2})",                        # 10:30 (24-hour)
            r"at\s+(\d{1,2})",                         # at 10
            r"(\d{1,2})\s*o'?clock",                   # 10 o'clock
        ]
        
        for pattern in time_patterns:
            match = re.search(pattern, user_input.lower())
            if match:
                time_str = match.group(1)
                
                # Convert to standard format if needed
                if time_str.isdigit():  # Just number
                    hour = int(time_str)
                    if 8 <= hour <= 11:
                        time_str = f"{hour}:00 AM"
                    elif hour == 12:
                        time_str = "12:00 PM"
                    elif 1 <= hour <= 5:  # 1-5 PM
                        time_str = f"{hour}:00 PM"
                    else:
                        time_str = f"{hour}:00 AM"
                
                print(f"DEBUG - Time pattern matched: '{match.group(1)}' -> '{time_str}'")
                return time_str
        return None
    
    def _convert_to_date(self, date_str: str):
        """Convert various date formats to MM/DD/YYYY"""
        try:
            today = datetime.now()
            
            if date_str.lower() == "today":
                return today.strftime("%m/%d/%Y")
            elif date_str.lower() == "tomorrow":
                tomorrow = today + timedelta(days=1)
                return tomorrow.strftime("%m/%d/%Y")
            elif "next week" in date_str.lower():
                next_week = today + timedelta(days=7)
                return next_week.strftime("%m/%d/%Y")
            elif "/" in date_str:
                # Handle MM/DD or MM/DD/YYYY
                parts = date_str.split("/")
                if len(parts) == 2:
                    return f"{parts[0].zfill(2)}/{parts[1].zfill(2)}/{today.year}"
                elif len(parts) == 3:
                    return f"{parts[0].zfill(2)}/{parts[1].zfill(2)}/{parts[2]}"
                return date_str
            elif date_str.lower() in ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday']:
                # Find next occurrence of this day
                days = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday']
                target_day = days.index(date_str.lower())
                current_day = today.weekday()
                
                days_ahead = target_day - current_day
                if days_ahead <= 0:  # Target day already happened this week
                    days_ahead += 7
                
                target_date = today + timedelta(days=days_ahead)
                return target_date.strftime("%m/%d/%Y")
            else:
                return date_str
        except Exception as e:
            print(f"DEBUG - Date conversion error: {e}")
            return date_str
    
    def _find_doctor_by_name(self, doctor_name: str, doctors_list: list):
        """Find doctor in the doctors list"""
        print(f"DEBUG - Searching for doctor: '{doctor_name}' in {len(doctors_list)} doctors")
        
        for i, doctor in enumerate(doctors_list):
            doctor_name_field = doctor.get("doctor", doctor.get("name", ""))
            print(f"DEBUG - Checking doctor {i}: '{doctor_name_field}'")
            
            if doctor_name.lower() in doctor_name_field.lower():
                print(f"DEBUG - MATCH FOUND: {doctor_name_field}")
                return doctor
        
        print(f"DEBUG - No match found for '{doctor_name}'")
        return None
    
    def _get_available_slots(self, doctor_name: str):
        """Get available appointment slots for a doctor"""
        try:
            print(f"DEBUG - Getting slots for doctor: {doctor_name}")
            
            # Generate sample available slots for next 7 days
            slots = []
            for i in range(1, 8):  # Next 7 days
                date = (datetime.now() + timedelta(days=i))
                if date.weekday() < 5:  # Monday to Friday only
                    date_str = date.strftime("%m/%d/%Y")
                    # Sample time slots
                    times = ["9:00 AM", "10:00 AM", "11:00 AM", "2:00 PM", "3:00 PM", "4:00 PM"]
                    for time in times:
                        slots.append({
                            "date": date_str,
                            "time": time,
                            "doctor": doctor_name,
                            "available": True
                        })
            
            print(f"DEBUG - Generated {len(slots)} slots")
            return slots[:15]  # Return first 15 slots
            
        except Exception as e:
            print(f"Error getting available slots: {e}")
            return []
    
    def _format_available_slots(self, slots: list):
        """Format available slots for display"""
        if not slots:
            return "No available slots found."
        
        # Group by date
        slots_by_date = {}
        for slot in slots[:10]:  # Show first 10 slots
            date = slot["date"]
            if date not in slots_by_date:
                slots_by_date[date] = []
            slots_by_date[date].append(slot["time"])
        
        formatted_text = ""
        for date, times in slots_by_date.items():
            formatted_text += f"{date}: {', '.join(times)}\n"
        
        return formatted_text.strip()
    
    def _validate_slot_availability(self, date: str, time: str, available_slots: list):
        """Check if selected slot is available"""
        for slot in available_slots:
            if slot["date"] == date and slot["time"] == time and slot["available"]:
                return True
        return False
    
    def _get_times_for_date(self, date: str, available_slots: list):
        """Get available times for a specific date"""
        times = []
        for slot in available_slots:
            if slot["date"] == date and slot["available"]:
                times.append(slot["time"])
        return times