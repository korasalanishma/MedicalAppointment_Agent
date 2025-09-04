# node/remindernode.py
from datetime import datetime, timedelta
from state import AgentState
from connection import get_database
from utils.emailsender import EmailSender
import threading
import time

class ReminderNode:
    def __init__(self):
        self.db = get_database()
        self.appointments_collection = self.db.appointments
        self.reminders_collection = self.db.reminders
        self.email_sender = EmailSender()
    
    def process(self, state: AgentState, config=None) -> AgentState:
        """Set up automated reminder system"""
        
        try:
            # Schedule 3 reminders
            reminders_scheduled = self._schedule_reminders(state)
            
            if reminders_scheduled:
                response = "Reminder system activated! You'll receive 3 automated reminders: 72 hours, 24 hours, and 2 hours before your appointment."
                state.reminders_scheduled = True
            else:
                response = "Appointment confirmed, but there was an issue setting up reminders. Our staff will contact you manually."
                state.reminders_scheduled = False
            
            # Ensure messages is a list
            if not hasattr(state, 'messages') or not isinstance(state.messages, list):
                state.messages = []
            state.messages.append({"role": "assistant", "content": response})
            
        except Exception as e:
            # Ensure errors is a list
            if not hasattr(state, 'errors') or not isinstance(state.errors, list):
                state.errors = []
            state.errors.append(f"Reminder scheduling error: {str(e)}")
            
            response = "Appointment confirmed. Manual reminders will be sent by our staff."
            
            if not hasattr(state, 'messages') or not isinstance(state.messages, list):
                state.messages = []
            state.messages.append({"role": "assistant", "content": response})
        
        return state
    
    def _schedule_reminders(self, state: AgentState):
        """Schedule the 3 automated reminders"""
        try:
            appointment_date = getattr(state, 'appointment_date', '')
            appointment_time = getattr(state, 'appointment_time', '')
            
            if not appointment_date or not appointment_time:
                return False
                
            appointment_datetime = self._parse_appointment_datetime(
                appointment_date, 
                appointment_time
            )
            
            # Calculate reminder times
            reminder_times = {
                "reminder_1": appointment_datetime - timedelta(hours=72),  # 3 days before
                "reminder_2": appointment_datetime - timedelta(hours=24),  # 1 day before  
                "reminder_3": appointment_datetime - timedelta(hours=2)    # 2 hours before
            }
            
            # Create reminder records
            for reminder_type, reminder_time in reminder_times.items():
                self._create_reminder_record(state, reminder_type, reminder_time)
            
            # In a real system, you'd use a job scheduler like Celery or APScheduler
            # For demo purposes, we'll simulate scheduling
            self._simulate_reminder_scheduling(state, reminder_times)
            
            return True
            
        except Exception as e:
            print(f"Error scheduling reminders: {e}")
            return False
    
    def _parse_appointment_datetime(self, date_str: str, time_str: str):
        """Parse appointment date and time into datetime object"""
        try:
            # Parse date (MM/DD/YYYY format)
            date_obj = datetime.strptime(date_str, "%m/%d/%Y")
            
            # Parse time (handle both 12-hour and 24-hour formats)
            if "AM" in time_str.upper() or "PM" in time_str.upper():
                time_obj = datetime.strptime(time_str, "%I:%M %p").time()
            else:
                time_obj = datetime.strptime(time_str, "%H:%M").time()
            
            # Combine date and time
            appointment_datetime = datetime.combine(date_obj.date(), time_obj)
            return appointment_datetime
            
        except Exception as e:
            print(f"Error parsing appointment datetime: {e}")
            # Default to next day if parsing fails
            return datetime.now() + timedelta(days=1)
    
    def _create_reminder_record(self, state: AgentState, reminder_type: str, reminder_time: datetime):
        """Create reminder record in database"""
        try:
            reminder_data = {
                "appointment_id": getattr(state, 'appointment_id', None),
                "patient_name": getattr(state, 'patient_name', ''),
                "patient_email": getattr(state, 'patient_email', ''),
                "patient_phone": getattr(state, 'patient_phone', ''),
                "reminder_type": reminder_type,
                "scheduled_time": reminder_time,
                "appointment_date": getattr(state, 'appointment_date', ''),
                "appointment_time": getattr(state, 'appointment_time', ''),
                "doctor_name": getattr(state, 'preferred_doctor', ''),
                "status": "scheduled",
                "sent": False,
                "created_at": datetime.now()
            }
            
            self.reminders_collection.insert_one(reminder_data)
            
        except Exception as e:
            print(f"Error creating reminder record: {e}")
    
    def _simulate_reminder_scheduling(self, state: AgentState, reminder_times: dict):
        """Simulate reminder scheduling (in production, use proper job scheduler)"""
        # This is a simulation for demo purposes
        # In production, use Celery, APScheduler, or cloud-based schedulers
        
        reminder_schedule = {
            "reminder_1": {
                "time": reminder_times["reminder_1"].strftime("%m/%d/%Y at %I:%M %p"),
                "type": "Regular Reminder",
                "content": "Standard appointment reminder"
            },
            "reminder_2": {
                "time": reminder_times["reminder_2"].strftime("%m/%d/%Y at %I:%M %p"), 
                "type": "Form Check Reminder",
                "content": "Check if forms are completed"
            },
            "reminder_3": {
                "time": reminder_times["reminder_3"].strftime("%m/%d/%Y at %I:%M %p"),
                "type": "Final Confirmation",
                "content": "Final confirmation with cancellation option"
            }
        }
        
        # Store schedule in appointment record
        appointment_id = getattr(state, 'appointment_id', None)
        if appointment_id:
            self.appointments_collection.update_one(
                {"_id": appointment_id},
                {"$set": {"reminder_schedule": reminder_schedule}}
            )
    
    def send_reminder_1(self, appointment_data: dict):
        """Send first reminder (72 hours before) - Regular reminder"""
        try:
            email_subject = f"Appointment Reminder - {appointment_data.get('appointment_date', 'TBD')} at {appointment_data.get('appointment_time', 'TBD')}"
            
            email_body = f"""
Dear {appointment_data.get('patient_name', 'Patient')},

This is a friendly reminder about your upcoming appointment:

Appointment Details:
• Doctor: {appointment_data.get('doctor_name', 'TBD')}
• Date: {appointment_data.get('appointment_date', 'TBD')}
• Time: {appointment_data.get('appointment_time', 'TBD')}

Reminders:
• Please arrive 15 minutes early
• Bring your insurance card and valid ID
• Complete any intake forms we sent you

If you need to reschedule or cancel, please call (555) 123-4567.

See you soon!
            """
            
            # Send email
            email_sent = self.email_sender.send_email(
                to_email=appointment_data.get('patient_email', ''),
                subject=email_subject,
                body=email_body
            )
            
            # Send SMS (simulated)
            sms_sent = self.email_sender.send_sms(
                phone=appointment_data.get('patient_phone', ''),
                message=f"Reminder: Appointment with {appointment_data.get('doctor_name', 'doctor')} on {appointment_data.get('appointment_date', 'TBD')} at {appointment_data.get('appointment_time', 'TBD')}. Call (555) 123-4567 if changes needed."
            )
            
            return email_sent and sms_sent
            
        except Exception as e:
            print(f"Error sending reminder 1: {e}")
            return False
    
    def send_reminder_2(self, appointment_data: dict):
        """Send second reminder (24 hours before) - Form completion check"""
        try:
            email_subject = f"Tomorrow's Appointment + Form Check - {appointment_data.get('appointment_time', 'TBD')}"
            
            email_body = f"""
Dear {appointment_data.get('patient_name', 'Patient')},

Your appointment is tomorrow!

Tomorrow's Appointment:
• Doctor: {appointment_data.get('doctor_name', 'TBD')}
• Time: {appointment_data.get('appointment_time', 'TBD')}

Quick Questions:
1. Have you completed your patient intake forms?
2. Do you still plan to attend your appointment?

If everything is ready, no action needed!
If you need to cancel or haven't completed forms, please call (555) 123-4567.

Thank you!
            """
            
            # Send email with form check
            email_sent = self.email_sender.send_email(
                to_email=appointment_data.get('patient_email', ''),
                subject=email_subject,
                body=email_body
            )
            
            # Send SMS with form check
            sms_sent = self.email_sender.send_sms(
                phone=appointment_data.get('patient_phone', ''),
                message=f"Appointment tomorrow at {appointment_data.get('appointment_time', 'TBD')}. Forms completed? Still attending? Call (555) 123-4567 if changes needed."
            )
            
            return email_sent and sms_sent
            
        except Exception as e:
            print(f"Error sending reminder 2: {e}")
            return False
    
    def send_reminder_3(self, appointment_data: dict):
        """Send third reminder (2 hours before) - Final confirmation"""
        try:
            email_subject = f"Final Reminder - Appointment in 2 Hours"
            
            email_body = f"""
Dear {appointment_data.get('patient_name', 'Patient')},

Your appointment is in 2 hours!

Today's Appointment:
• Doctor: {appointment_data.get('doctor_name', 'TBD')}
• Time: {appointment_data.get('appointment_time', 'TBD')}
• Location: [Clinic Address]

Final Confirmation:
Are you still planning to attend?

Need to Cancel?
If you can't make it, please call (555) 123-4567 IMMEDIATELY and let us know the reason for cancellation.

Before You Come:
• Arrive 15 minutes early
• Bring insurance card and ID
• Bring completed forms

Looking forward to seeing you!
            """
            
            # Send final confirmation email
            email_sent = self.email_sender.send_email(
                to_email=appointment_data.get('patient_email', ''),
                subject=email_subject,
                body=email_body
            )
            
            # Send final SMS
            sms_sent = self.email_sender.send_sms(
                phone=appointment_data.get('patient_phone', ''),
                message=f"FINAL REMINDER: Appointment with {appointment_data.get('doctor_name', 'doctor')} in 2 hours. Still attending? Call (555) 123-4567 if canceling."
            )
            
            return email_sent and sms_sent
            
        except Exception as e:
            print(f"Error sending reminder 3: {e}")
            return False