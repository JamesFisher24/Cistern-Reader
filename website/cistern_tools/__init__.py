import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
from picamera2 import Picamera2
from datetime import datetime
import re
import os
import json
from crontab import CronTab
import RPi.GPIO as GPIO
import subprocess

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

config_path = os.path.join(BASE_DIR, 'config.json')
config = {}
if os.path.exists(config_path):
    with open(config_path, 'r') as f:
        try:
            config = json.load(f)
        except Exception:
            pass

def log(value):
    log_path = os.path.join(BASE_DIR, 'server.log')
    with open(log_path, 'a') as server_log:
        server_log.write(str(value) + "\n")

def capture():
    time = datetime.now()
    time = time.strftime("%Y-%m-%d %H:%M:%S")
    log(f"Taking picture: {time}")
    try:
        picam2 = Picamera2()
        picam2.start(show_preview=False)
        photo_path = os.path.join(BASE_DIR, 'website', 'static', 'photos', f"{time}.jpg")
        picam2.start_and_capture_files(photo_path)
        picam2.stop()
        picam2.close()
    except Exception as e:
        log(f"camera capture error {e}")
    return time

def send_email(recipiants,subject,body,filepath):
    time = datetime.now()
    time = time.strftime("%Y-%m-%d %H:%M:%S")
    log(f"Sending email: {time}")
    smtp_port = 587
    smtp_server = "smtp.gmail.com"
    email_from = config.get("SMTP_EMAIL", "")
    pswd = config.get("SMTP_PASSWORD", "")
    try:
        for person in recipiants:
            log(f"sending to: {person}")
            msg = MIMEMultipart()
            msg['From'] = email_from
            msg['To'] = person
            msg['Subject'] = subject
            msg.attach(MIMEText(body, 'plain'))
            if filepath != '':
                attachment= open(filepath, 'rb')
                attachment_package = MIMEBase('application', 'octet-stream')
                attachment_package.set_payload((attachment).read())
                encoders.encode_base64(attachment_package)
                attachment_package.add_header('Content-Disposition', "attachment; filename= " + filepath)
                msg.attach(attachment_package)
            text = msg.as_string()
            TIE_server = smtplib.SMTP(smtp_server, smtp_port)
            TIE_server.starttls()
            TIE_server.login(email_from, pswd)
            TIE_server.sendmail(email_from, person, text)
        TIE_server.quit()
        log(f"Email successful {time}")
        return 1
    except Exception as e:
        log(f"ERROR email error {e}")
        return e

def sort_images():
    image_directory = os.path.join(BASE_DIR, 'website', 'static', 'photos')
    pattern = re.compile(r'(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}(?:\.\d*)?)\.jpg')
    def extract_datetime(filename):
        match = pattern.search(filename)
        if match:
            return datetime.strptime(match.group(1), '%Y-%m-%d %H:%M:%S.%f' if '.' in match.group(1) else '%Y-%m-%d %H:%M:%S')
        return None
    image_files = []
    if os.path.exists(image_directory):
        image_files = [f for f in os.listdir(image_directory) if f.endswith('.jpg')]
    sorted_files = sorted(image_files, key=extract_datetime)
    return sorted_files

def set_cron(cron_string):
    log("setting corontab...")
    cron_user = config.get('CRON_USER', 'admin')
    cron = CronTab(user=cron_user)
    log("Current Crontab Entries:")
    for job in cron:
        log(f"Command: {job.command}, Comment: {job.comment}")
    unique_identifier = 'Main_schedule'
    job_to_modify = None
    for job in cron:
        if unique_identifier in job.comment:
            job_to_modify = job
            break
    if job_to_modify:
        job_to_modify.setall(cron_string)
        capture_path = os.path.join(BASE_DIR, 'capture.py')
        job_to_modify.set_command(capture_path)
        cron.write()
        
        schedule_path = os.path.join(BASE_DIR, 'schedule.txt')
        with open(schedule_path, 'w') as file:
            file.write(cron_string)
        
    
        log("Job modified successfully!")
    else:
        log("Job not found.")

def set_led(state):
    try:
        GPIO.setmode(GPIO.BCM)
        GPIO.setwarnings(False)
        led_pins = [27,22]
        for pin in led_pins:
            GPIO.setup(pin, GPIO.OUT)
        if state == 1:
            log("turning LEDs on")
            for pin in led_pins:
                GPIO.output(pin, GPIO.HIGH)
                
        elif state == 0:
            log("turning LEDs off")
            for pin in led_pins:
                GPIO.output(pin, GPIO.LOW)
            GPIO.cleanup()
            
    except Exception as e:
        log(f"ERROR seting LEDs {e}")
        


def parse_cron_string(cron_string):
    minute, hour, day_of_month, month, day_of_week = cron_string.split()
    
    if day_of_week != '*':
        schedule = 'weekly'
    elif day_of_month != '*':
        schedule = 'monthly'
    elif hour != '*':
        schedule = 'daily'
    else:
        schedule = 'hourly'
    
    return {
        'schedule': schedule,
        'minute': minute,
        'hour': hour,
        'day_of_month': day_of_month,
        'month': month,
        'day_of_week': day_of_week
    }



def get_available_space():
    log("getting available space")
    result = subprocess.run(['df', '-h', '/'], stdout=subprocess.PIPE, text=True)
    lines = result.stdout.splitlines()
    if len(lines) > 1:
        columns = lines[1].split()
        if len(columns) > 3:
            available_space = columns[3]
            log(f"storage: {available_space}")
            return available_space
    return "Unknown"


if __name__ == "__main__":
    available_space = get_available_space()
    print(f"Available space on the main filesystem: {available_space}")
