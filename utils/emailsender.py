# utils/email_sender.py
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import os
from datetime import datetime

class EmailSender:
    def __init__(self):
        # In production, these would come from environment variables
        self.smtp_server = "smtp.gmail.com"  # or your email provider
        self.smtp_port = 587
        self.sender_email = os.getenv("SENDER_EMAIL", "medical.clinic@example.com")
        self.sender_password = os.getenv("SENDER_PASSWORD", "")
    
    def send_email(self, to_email: str, subject: str, body: str):
        """Send email to patient"""
        try:
            # For demo purposes, we'll simulate email sending
            print(f"📧 EMAIL SENT TO: {to_email}")
            print(f"📧 SUBJECT: {subject}")
            print(f"📧 BODY: {body[:100]}...")
            
            # Log email to file for demo
            self._log_email(to_email, subject, body, "email")
            
            return True
            
        except Exception as e:
            print(f"Error sending email: {e}")
            return False
    
    def send_sms(self, phone: str, message: str):
        """Send SMS to patient"""
        try:
            # For demo purposes, we'll simulate SMS sending
            print(f"📱 SMS SENT TO: {phone}")
            print(f"📱 MESSAGE: {message}")
            
            # Log SMS to file for demo
            self._log_email(phone, "SMS", message, "sms")
            
            return True
            
        except Exception as e:
            print(f"Error sending SMS: {e}")
            return False
    
    def send_forms_email(self, to_email: str, subject: str, body: str):
        """Send patient intake forms via email"""
        try:
            # In production, this would attach actual PDF forms
            forms_body = body + "\n\n📎 Attached Forms:\n• Medical History Form\n• Insurance Information Form\n• Privacy Policy"
            
            return self.send_email(to_email, subject, forms_body)
            
        except Exception as e:
            print(f"Error sending forms email: {e}")
            return False
    
    def _log_email(self, recipient: str, subject: str, body: str, message_type: str):
        """Log sent messages for demo purposes"""
        try:
            log_folder = "communication_logs"
            if not os.path.exists(log_folder):
                os.makedirs(log_folder)
            
            log_file = os.path.join(log_folder, f"{message_type}_log.txt")
            
            with open(log_file, "a", encoding="utf-8") as f:
                f.write(f"\n{'='*50}\n")
                f.write(f"TIMESTAMP: {datetime.now()}\n")
                f.write(f"TYPE: {message_type.upper()}\n")
                f.write(f"RECIPIENT: {recipient}\n")
                f.write(f"SUBJECT: {subject}\n")
                f.write(f"BODY:\n{body}\n")
                f.write(f"{'='*50}\n")
            
        except Exception as e:
            print(f"Error logging message: {e}")
    
    def _send_real_email(self, to_email: str, subject: str, body: str):
        """Actual email sending implementation (for production use)"""
        try:
            # Create message
            msg = MIMEMultipart()
            msg['From'] = self.sender_email
            msg['To'] = to_email
            msg['Subject'] = subject
            
            # Add body to email
            msg.attach(MIMEText(body, 'plain'))
            
            # Create SMTP session
            server = smtplib.SMTP(self.smtp_server, self.smtp_port)
            server.starttls()  # Enable security
            server.login(self.sender_email, self.sender_password)
            
            # Send email
            text = msg.as_string()
            server.sendmail(self.sender_email, to_email, text)
            server.quit()
            
            return True
            
        except Exception as e:
            print(f"Error sending real email: {e}")
            return False