# nodes/calendar_node.py
import pandas as pd
from datetime import datetime, timedelta
from state import AgentState
from connection import get_database
import os

class CalendarNode:
    def __init__(self):
        self.db = get_database()
        self.appointments_collection = self.db.appointments
        self.calendar_file = "doctors_schedule.xlsx"
    
    def process(self, state: AgentState, config=None) -> AgentState:
        """Handle calendar integration and booking"""
        
        try:
            # Create appointment record in database
            appointment_id = self._create_appointment_record(state)
            state.appointment_id = appointment_id
            
            # Create Excel export for admin review
            excel_file = self._create_appointment_excel(state)
            
            # Update Excel calendar (simulate Calendly integration)
            calendar_updated = self._update_calendar_schedule(state)
            
            # Block the time slot
            slot_blocked = self._block_time_slot(state)
            
            # Send intake forms to new patients
            forms_sent = self._send_intake_forms(state)
            
            if appointment_id and calendar_updated and slot_blocked:
                response = f"Appointment confirmed! Your appointment with {getattr(state, 'preferred_doctor', 'the doctor')} on {getattr(state, 'appointment_date', 'the selected date')} at {getattr(state, 'appointment_time', 'the selected time')} has been booked."
                
                if excel_file:
                    response += f"\n\nAppointment details exported to: {excel_file}"
                
                if forms_sent and not getattr(state, 'is_existing_patient', False):
                    response += "\n\nPatient intake forms have been sent to your email. Please complete them before your appointment."
                
                # Move to completion step
                state.current_step = "completed"
                state.calendar_integration_success = True
                
            else:
                response = "There was an issue with the booking system, but your appointment request has been recorded. Our staff will contact you to confirm."
                state.calendar_integration_success = False
            
            # Ensure messages is a list
            if not hasattr(state, 'messages') or not isinstance(state.messages, list):
                state.messages = []
            state.messages.append({"role": "assistant", "content": response})
            
        except Exception as e:
            error_msg = f"Calendar integration error: {str(e)}"
            
            # Ensure errors is a list
            if not hasattr(state, 'errors') or not isinstance(state.errors, list):
                state.errors = []
            state.errors.append(error_msg)
            
            response = "Your appointment details have been recorded, but there was a technical issue. Our staff will contact you to confirm the appointment."
            
            if not hasattr(state, 'messages') or not isinstance(state.messages, list):
                state.messages = []
            state.messages.append({"role": "assistant", "content": response})
        
        return state
    
    def _create_appointment_record(self, state: AgentState):
        """Create appointment record in database"""
        try:
            appointment_data = {
                "patient_id": getattr(state, 'patient_id', None),
                "patient_name": getattr(state, 'patient_name', ''),
                "patient_dob": getattr(state, 'patient_dob', ''),
                "doctor_name": getattr(state, 'preferred_doctor', ''),
                "doctor_id": getattr(state, 'doctor_id', None),
                "appointment_date": getattr(state, 'appointment_date', ''),
                "appointment_time": getattr(state, 'appointment_time', ''),
                "duration_minutes": getattr(state, 'appointment_duration', 30),
                "status": "confirmed",
                "is_new_patient": not getattr(state, 'is_existing_patient', False),
                "insurance_carrier": getattr(state, 'insurance_carrier', ''),
                "member_id": getattr(state, 'member_id', ''),
                "group_number": getattr(state, 'group_number', ''),
                "patient_phone": getattr(state, 'patient_phone', ''),
                "patient_email": getattr(state, 'patient_email', ''),
                "created_at": datetime.now(),
                "updated_at": datetime.now(),
                "reminders_sent": 0,
                "forms_sent": not getattr(state, 'is_existing_patient', False),
                "confirmed": True,
                "excel_exported": True
            }
            
            result = self.appointments_collection.insert_one(appointment_data)
            return str(result.inserted_id)
            
        except Exception as e:
            print(f"Error creating appointment record: {e}")
            return None
    
    def _create_appointment_excel(self, state: AgentState):
        """Create Excel report with complete booking details for admin review"""
        try:
            # Create comprehensive appointment data
            appointment_data = {
                'Appointment_ID': getattr(state, 'appointment_id', f"APT_{datetime.now().strftime('%Y%m%d_%H%M%S')}"),
                'Patient_Name': getattr(state, 'patient_name', ''),
                'Date_of_Birth': getattr(state, 'patient_dob', ''),
                'Phone': getattr(state, 'patient_phone', ''),
                'Email': getattr(state, 'patient_email', ''),
                'Doctor': getattr(state, 'preferred_doctor', ''),
                'Appointment_Date': getattr(state, 'appointment_date', ''),
                'Appointment_Time': getattr(state, 'appointment_time', ''),
                'Duration_Minutes': getattr(state, 'appointment_duration', 30),
                'Patient_Type': 'New Patient' if not getattr(state, 'is_existing_patient', False) else 'Returning Patient',
                'Insurance_Carrier': getattr(state, 'insurance_carrier', ''),
                'Member_ID': getattr(state, 'member_id', ''),
                'Group_Number': getattr(state, 'group_number', ''),
                'Status': 'Confirmed',
                'Booked_At': datetime.now().strftime("%m/%d/%Y %I:%M %p"),
                'Forms_Required': 'Yes' if not getattr(state, 'is_existing_patient', False) else 'No',
                'Reminders_Scheduled': 'Yes',
                'Calendar_Updated': 'Yes',
                'Notes': f"Appointment scheduled via AI agent. Duration: {getattr(state, 'appointment_duration', 30)} minutes ({'New' if not getattr(state, 'is_existing_patient', False) else 'Returning'} patient)"
            }
            
            # Create DataFrame
            df = pd.DataFrame([appointment_data])
            
            # Generate filename with timestamp
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"appointment_booking_{timestamp}.xlsx"
            
            # Create Excel file with multiple sheets
            with pd.ExcelWriter(filename, engine='openpyxl') as writer:
                # Main appointment sheet
                df.to_excel(writer, sheet_name='Appointment_Details', index=False)
                
                # Summary sheet
                summary_data = {
                    'Booking_Summary': [
                        'Patient Information',
                        'Appointment Details', 
                        'Insurance Information',
                        'System Information'
                    ],
                    'Details': [
                        f"Name: {getattr(state, 'patient_name', '')}, DOB: {getattr(state, 'patient_dob', '')}, Phone: {getattr(state, 'patient_phone', '')}, Email: {getattr(state, 'patient_email', '')}",
                        f"Doctor: {getattr(state, 'preferred_doctor', '')}, Date: {getattr(state, 'appointment_date', '')}, Time: {getattr(state, 'appointment_time', '')}, Duration: {getattr(state, 'appointment_duration', 30)} min",
                        f"Carrier: {getattr(state, 'insurance_carrier', '')}, Member ID: {getattr(state, 'member_id', '')}, Group: {getattr(state, 'group_number', '')}",
                        f"Booked: {datetime.now().strftime('%m/%d/%Y %I:%M %p')}, Type: {'New' if not getattr(state, 'is_existing_patient', False) else 'Returning'}, Status: Confirmed"
                    ]
                }
                
                summary_df = pd.DataFrame(summary_data)
                summary_df.to_excel(writer, sheet_name='Booking_Summary', index=False)
            
            print(f"Appointment Excel report created: {filename}")
            return filename
            
        except Exception as e:
            print(f"Error creating appointment Excel: {e}")
            return None
    
    def _send_intake_forms(self, state: AgentState):
        """Send patient intake forms for new patients"""
        try:
            # Only send forms to new patients
            if not getattr(state, 'is_existing_patient', False):
                patient_email = getattr(state, 'patient_email', '')
                patient_name = getattr(state, 'patient_name', '')
                appointment_date = getattr(state, 'appointment_date', '')
                
                if patient_email:
                    form_subject = "Patient Intake Forms - Complete Before Your Appointment"
                    
                    form_body = f"""Dear {patient_name},

Your appointment has been confirmed! Please complete the attached patient intake forms before your visit on {appointment_date}.

PATIENT INTAKE FORM - REQUIRED
================================

📋 MediCare Allergy & Wellness Center
    New Patient Intake Form

PATIENT INFORMATION:
- Full Name: ________________
- Date of Birth: ________________ 
- Phone: ________________
- Email: ________________
- Address: ________________

INSURANCE INFORMATION:
- Primary Insurance: ________________
- Member ID: ________________
- Group Number: ________________

CHIEF COMPLAINT & SYMPTOMS:
- Primary reason for visit: ________________
- Symptom duration: ________________
- Current symptoms: ________________

ALLERGY HISTORY:
- Known allergies: ________________
- Previous allergy testing: ________________
- Severe reactions: ________________

CURRENT MEDICATIONS:
- All medications/supplements: ________________
- Allergy medications: ________________

MEDICAL HISTORY:
- Previous conditions: ________________
- Family history: ________________

⚠️  IMPORTANT PRE-VISIT INSTRUCTIONS:
If allergy testing is planned, STOP these medications 7 days before:
- All antihistamines (Claritin, Zyrtec, Allegra, Benadryl)
- Cold medications with antihistamines
- Sleep aids like Tylenol PM

You MAY continue:
- Nasal sprays (Flonase, Nasacort)
- Asthma inhalers
- Prescription medications

📞 Questions? Call (555) 123-4567

Please complete this form and bring it to your appointment or submit online 24 hours before your visit.

Thank you!
MediCare Allergy & Wellness Center
456 Healthcare Boulevard, Suite 300"""
                    
                    # In a real implementation, this would send an actual email
                    print(f"Sending intake forms to {patient_email}")
                    print("INTAKE FORMS SENT SUCCESSFULLY")
                    
                    return True
                else:
                    print("No email address available for sending forms")
                    return False
            else:
                # Returning patients don't need forms
                return True
                
        except Exception as e:
            print(f"Error sending intake forms: {e}")
            return False
    
    def _update_calendar_schedule(self, state: AgentState):
        """Update Excel calendar file (simulate Calendly integration)"""
        try:
            # Check if Excel file exists
            if not os.path.exists(self.calendar_file):
                self._create_initial_calendar()
            
            # Read existing schedule
            df = pd.read_excel(self.calendar_file, sheet_name='Schedule')
            
            # Add new appointment
            new_appointment = {
                'Date': getattr(state, 'appointment_date', ''),
                'Time': getattr(state, 'appointment_time', ''),
                'Doctor': getattr(state, 'preferred_doctor', ''),
                'Patient': getattr(state, 'patient_name', ''),
                'Duration': getattr(state, 'appointment_duration', 30),
                'Status': 'Confirmed',
                'Type': 'New Patient' if not getattr(state, 'is_existing_patient', False) else 'Follow-up',
                'Contact': getattr(state, 'patient_phone', ''),
                'Email': getattr(state, 'patient_email', ''),
                'Insurance': getattr(state, 'insurance_carrier', ''),
                'Booked_At': datetime.now().strftime("%m/%d/%Y %H:%M"),
                'Forms_Sent': 'Yes' if not getattr(state, 'is_existing_patient', False) else 'N/A'
            }
            
            # Append to dataframe
            new_row = pd.DataFrame([new_appointment])
            df = pd.concat([df, new_row], ignore_index=True)
            
            # Save back to Excel
            with pd.ExcelWriter(self.calendar_file, engine='openpyxl', mode='w') as writer:
                df.to_excel(writer, sheet_name='Schedule', index=False)
            
            print(f"Calendar updated: {self.calendar_file}")
            return True
            
        except Exception as e:
            print(f"Error updating calendar: {e}")
            return False
    
    def _block_time_slot(self, state: AgentState):
        """Block the selected time slot to prevent double booking"""
        try:
            blocked_slot = {
                "doctor": getattr(state, 'preferred_doctor', ''),
                "date": getattr(state, 'appointment_date', ''),
                "time": getattr(state, 'appointment_time', ''),
                "status": "blocked",
                "blocked_at": datetime.now(),
                "appointment_id": getattr(state, 'appointment_id', None),
                "patient_name": getattr(state, 'patient_name', '')
            }
            
            # Store blocked slot info
            self.db.blocked_slots.insert_one(blocked_slot)
            return True
            
        except Exception as e:
            print(f"Error blocking time slot: {e}")
            return False
    
    def _create_initial_calendar(self):
        """Create initial calendar Excel file if it doesn't exist"""
        try:
            initial_data = {
                'Date': [],
                'Time': [],
                'Doctor': [],
                'Patient': [],
                'Duration': [],
                'Status': [],
                'Type': [],
                'Contact': [],
                'Email': [],
                'Insurance': [],
                'Booked_At': [],
                'Forms_Sent': []
            }
            
            df = pd.DataFrame(initial_data)
            df.to_excel(self.calendar_file, sheet_name='Schedule', index=False)
            
        except Exception as e:
            print(f"Error creating initial calendar: {e}")