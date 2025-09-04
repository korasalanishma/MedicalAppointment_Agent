# node/confirmationnode.py
import pandas as pd
from datetime import datetime
from state import AgentState
from connection import get_database
from utils.excelhandler import ExcelHandler
from utils.emailsender import EmailSender

class ConfirmationNode:
    def __init__(self):
        self.db = get_database()
        self.appointments_collection = self.db.appointments
        self.excel_handler = ExcelHandler()
        self.email_sender = EmailSender()
    
    def process(self, state: AgentState, config=None) -> AgentState:
        """Handle appointment confirmation and export"""
        
        try:
            # Create confirmation summary
            confirmation_details = self._create_confirmation_summary(state)
            state.confirmation_details = confirmation_details
            
            # Export to Excel for admin review
            excel_file = self._export_to_excel(state)
            
            # Send confirmation email
            email_sent = self._send_confirmation_email(state)
            
            # Distribute patient intake forms
            forms_sent = self._send_intake_forms(state)
            
            # Update appointment status
            self._update_appointment_status(state)
            
            # Generate final confirmation response
            response = self._generate_confirmation_response(state, excel_file, email_sent, forms_sent)
            
            state.appointment_confirmed = True
            state.current_step = "completed"
            
            # Ensure messages is a list
            if not hasattr(state, 'messages') or not isinstance(state.messages, list):
                state.messages = []
            state.messages.append({"role": "assistant", "content": response})
            
        except Exception as e:
            error_msg = f"Confirmation error: {str(e)}"
            
            # Ensure errors is a list
            if not hasattr(state, 'errors') or not isinstance(state.errors, list):
                state.errors = []
            state.errors.append(error_msg)
            
            response = "Your appointment has been scheduled, but there was an issue with the confirmation system. Our staff will contact you shortly with confirmation details."
            
            if not hasattr(state, 'messages') or not isinstance(state.messages, list):
                state.messages = []
            state.messages.append({"role": "assistant", "content": response})
        
        return state
    
    def _create_confirmation_summary(self, state: AgentState):
        """Create detailed confirmation summary"""
        return {
            "appointment_id": getattr(state, 'appointment_id', None),
            "patient_name": getattr(state, 'patient_name', ''),
            "patient_phone": getattr(state, 'patient_phone', ''),
            "patient_email": getattr(state, 'patient_email', ''),
            "doctor": getattr(state, 'preferred_doctor', ''),
            "date": getattr(state, 'appointment_date', ''),
            "time": getattr(state, 'appointment_time', ''),
            "duration": f"{getattr(state, 'appointment_duration', 30)} minutes",
            "patient_type": "New Patient" if not getattr(state, 'is_existing_patient', False) else "Returning Patient",
            "insurance_carrier": getattr(state, 'insurance_carrier', ''),
            "member_id": getattr(state, 'member_id', ''),
            "group_number": getattr(state, 'group_number', ''),
            "confirmation_time": datetime.now().strftime("%m/%d/%Y at %I:%M %p")
        }
    
    def _export_to_excel(self, state: AgentState):
        """Export appointment details to Excel for admin review"""
        try:
            appointment_data = {
                "Appointment_ID": getattr(state, 'appointment_id', ''),
                "Patient_Name": getattr(state, 'patient_name', ''),
                "Date": getattr(state, 'appointment_date', ''),
                "Time": getattr(state, 'appointment_time', ''),
                "Doctor": getattr(state, 'preferred_doctor', ''),
                "Duration_Minutes": getattr(state, 'appointment_duration', 30),
                "Patient_Type": "New" if not getattr(state, 'is_existing_patient', False) else "Returning",
                "Phone": getattr(state, 'patient_phone', ''),
                "Email": getattr(state, 'patient_email', ''),
                "Insurance_Carrier": getattr(state, 'insurance_carrier', ''),
                "Member_ID": getattr(state, 'member_id', ''),
                "Group_Number": getattr(state, 'group_number', ''),
                "Status": "Confirmed",
                "Booked_At": datetime.now().strftime("%m/%d/%Y %I:%M %p"),
                "Forms_Sent": "Pending",
                "Reminders_Scheduled": "Yes"
            }
            
            # Use Excel handler to create report
            filename = self.excel_handler.create_appointment_report(appointment_data)
            return filename
            
        except Exception as e:
            print(f"Error exporting to Excel: {e}")
            return None
    
    def _send_confirmation_email(self, state: AgentState):
        """Send appointment confirmation email"""
        try:
            confirmation_details = getattr(state, 'confirmation_details', {})
            
            email_subject = f"Appointment Confirmation - {confirmation_details.get('date', 'TBD')} at {confirmation_details.get('time', 'TBD')}"
            
            email_body = f"""
Dear {confirmation_details.get('patient_name', 'Patient')},

Your appointment has been successfully scheduled!

📅 Appointment Details:
• Doctor: {confirmation_details.get('doctor', 'TBD')}
• Date: {confirmation_details.get('date', 'TBD')}
• Time: {confirmation_details.get('time', 'TBD')}
• Duration: {confirmation_details.get('duration', '30 minutes')}
• Patient Type: {confirmation_details.get('patient_type', 'Patient')}

📋 Insurance Information:
• Carrier: {confirmation_details.get('insurance_carrier', 'Not provided')}
• Member ID: {confirmation_details.get('member_id', 'Not provided')}

📝 Next Steps:
• You will receive patient intake forms shortly
• Please arrive 15 minutes early
• Bring your insurance card and ID
• We'll send appointment reminders

📞 Contact Information:
If you need to reschedule or cancel, please call us at (555) 123-4567.

Thank you for choosing our medical practice!

Best regards,
Medical Scheduling Team
            """
            
            # Send email using email sender utility
            email_sent = self.email_sender.send_email(
                to_email=getattr(state, 'patient_email', ''),
                subject=email_subject,
                body=email_body
            )
            
            return email_sent
            
        except Exception as e:
            print(f"Error sending confirmation email: {e}")
            return False
    
    def _send_intake_forms(self, state: AgentState):
        """Send patient intake forms after appointment confirmation"""
        try:
            is_existing_patient = getattr(state, 'is_existing_patient', False)
            
            if not is_existing_patient:  # Only send forms to new patients
                patient_name = getattr(state, 'patient_name', 'Patient')
                appointment_date = getattr(state, 'appointment_date', 'TBD')
                appointment_time = getattr(state, 'appointment_time', 'TBD')
                patient_email = getattr(state, 'patient_email', '')
                
                form_email_subject = "Patient Intake Forms - Please Complete Before Your Appointment"
                
                form_email_body = f"""
Dear {patient_name},

Please complete the attached patient intake forms before your appointment on {appointment_date} at {appointment_time}.

📋 Forms to Complete:
• Medical History Form
• Insurance Information Form
• Privacy Policy Acknowledgment
• Emergency Contact Information

⏰ Please complete and bring these forms with you, or submit them online at least 24 hours before your appointment.

If you have any questions, please call us at (555) 123-4567.

Thank you!
                """
                
                # Send forms email
                forms_sent = self.email_sender.send_forms_email(
                    to_email=patient_email,
                    subject=form_email_subject,
                    body=form_email_body
                )
                
                # Update database
                appointment_id = getattr(state, 'appointment_id', None)
                if appointment_id:
                    self.appointments_collection.update_one(
                        {"_id": appointment_id},
                        {"$set": {"forms_sent": True, "forms_sent_at": datetime.now()}}
                    )
                
                return forms_sent
            else:
                return True  # Returning patients don't need forms
                
        except Exception as e:
            print(f"Error sending intake forms: {e}")
            return False
    
    def _update_appointment_status(self, state: AgentState):
        """Update appointment status in database"""
        try:
            appointment_id = getattr(state, 'appointment_id', None)
            confirmation_details = getattr(state, 'confirmation_details', {})
            is_existing_patient = getattr(state, 'is_existing_patient', False)
            
            if appointment_id:
                update_data = {
                    "status": "confirmed",
                    "confirmed_at": datetime.now(),
                    "confirmation_details": confirmation_details,
                    "forms_sent": not is_existing_patient,  # New patients get forms
                    "reminders_scheduled": True
                }
                
                self.appointments_collection.update_one(
                    {"_id": appointment_id},
                    {"$set": update_data}
                )
                
        except Exception as e:
            print(f"Error updating appointment status: {e}")
    
    def _generate_confirmation_response(self, state: AgentState, excel_file: str, email_sent: bool, forms_sent: bool):
        """Generate final confirmation response"""
        confirmation = getattr(state, 'confirmation_details', {})
        is_existing_patient = getattr(state, 'is_existing_patient', False)
        
        response = f"""
✅ **APPOINTMENT CONFIRMED!**

📅 **Appointment Summary:**
• Patient: {confirmation.get('patient_name', 'Patient')}
• Doctor: {confirmation.get('doctor', 'TBD')}
• Date & Time: {confirmation.get('date', 'TBD')} at {confirmation.get('time', 'TBD')}
• Duration: {confirmation.get('duration', '30 minutes')}
• Type: {confirmation.get('patient_type', 'Patient')}

📧 **Confirmations Sent:**
• Email confirmation: {'✅ Sent' if email_sent else '❌ Failed'}
• Intake forms: {'✅ Sent' if forms_sent else '❌ Not needed (returning patient)' if is_existing_patient else '❌ Failed'}

📋 **What's Next:**
• You'll receive 3 automatic reminders (3 days, 1 day, and 2 hours before)
• Please arrive 15 minutes early
• Bring your insurance card and valid ID
• Complete any forms we sent you

📞 **Need Changes?**
Call us at (555) 123-4567 to reschedule or cancel.

Thank you for choosing our practice! We look forward to seeing you.
        """
        
        return response.strip()