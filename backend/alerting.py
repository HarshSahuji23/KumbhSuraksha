# backend/alerting.py
import os
try:
    from twilio.rest import Client
except Exception:
    Client = None
import smtplib
from email.mime.text import MIMEText

class Alerting:
    def __init__(self):
        self.twilio_sid = os.getenv('TWILIO_SID')
        self.twilio_token = os.getenv('TWILIO_TOKEN')
        self.twilio_from = os.getenv('TWILIO_FROM')
        self.sms_to = os.getenv('ALERT_PHONE')
        self.smtp_host = os.getenv('SMTP_HOST')
        self.smtp_user = os.getenv('SMTP_USER')
        self.smtp_pass = os.getenv('SMTP_PASS')
        self.alert_emails = [e for e in (os.getenv('ALERT_EMAILS') or '').split(',') if e]

    def send_sms(self, message):
        if not (self.twilio_sid and self.twilio_token and self.twilio_from and self.sms_to and Client):
            print('Twilio not configured or client missing')
            return
        client = Client(self.twilio_sid, self.twilio_token)
        client.messages.create(body=message, from_=self.twilio_from, to=self.sms_to)

    def send_email(self, subject, body):
        if not (self.smtp_host and self.smtp_user and self.smtp_pass and self.alert_emails):
            print('SMTP not configured')
            return
        msg = MIMEText(body)
        msg['Subject'] = subject
        msg['From'] = self.smtp_user
        msg['To'] = ','.join(self.alert_emails)
        s = smtplib.SMTP(self.smtp_host)
        s.starttls()
        s.login(self.smtp_user, self.smtp_pass)
        s.sendmail(self.smtp_user, self.alert_emails, msg.as_string())
        s.quit()

    def send_alert(self, message):
        print('ALERT:', message)
        try:
            self.send_sms(message)
        except Exception as e:
            print('SMS failed', e)
        try:
            self.send_email('Kumbh Suraksha Alert', message)
        except Exception as e:
            print('Email failed', e)
