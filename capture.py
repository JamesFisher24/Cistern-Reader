#!/usr/bin/python3
import os
import json
from datetime import datetime
from time import sleep
from website import cistern_tools

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Load configuration
config_path = os.path.join(BASE_DIR, 'config.json')
config = {}
if os.path.exists(config_path):
    with open(config_path, 'r') as f:
        try:
            config = json.load(f)
        except json.JSONDecodeError:
            print("Error: config.json is not valid JSON.")

cistern_tools.set_led(1)
time = cistern_tools.capture()
cistern_tools.set_led(0)
imageName = f"{time}.jpg"

# Read contacts
email_file_path = os.path.join(BASE_DIR, 'email.txt')
phone_file_path = os.path.join(BASE_DIR, 'phone.txt')
gateway_file_path = os.path.join(BASE_DIR, 'mobile_gateway.txt')

email = ""
if os.path.exists(email_file_path):
    with open(email_file_path, 'r') as file:
        email = file.read().strip()

phone = ""
if os.path.exists(phone_file_path):
    with open(phone_file_path, 'r') as file:
        phone = file.read().strip()

gateway = ""
if os.path.exists(gateway_file_path):
    with open(gateway_file_path, 'r') as file:
        gateway = file.read().strip()

# Send emails
image_path = os.path.join(BASE_DIR, 'website', 'static', 'photos', imageName)

if email:
    cistern_tools.send_email([email], "Cistern reading", "Here is the latest reading from the cistern", image_path)

text = """Your latest water reading is available.    
http://cistern
"""

sms_recipients = []
if phone and gateway:
    sms_recipients.append(f"{phone}@{gateway}")

secondary_sms = config.get('SECONDARY_SMS_EMAIL', '')
if secondary_sms:
    sms_recipients.append(secondary_sms)

if sms_recipients:
    cistern_tools.send_email(sms_recipients, "Cistern reading", text, '')

def delete_old_images(directory, keep_count=12):
    if not os.path.exists(directory):
        return []
    image_files = [f for f in os.listdir(directory) if f.endswith('.jpg')]
    image_files.sort(key=lambda x: datetime.strptime(x, '%Y-%m-%d %H:%M:%S.jpg'), reverse=True)
    recent_images = image_files[:keep_count]
    for image in image_files[keep_count:]:
        os.remove(os.path.join(directory, image))
    return recent_images

directory = os.path.join(BASE_DIR, 'website', 'static', 'photos')
sleep(10)
most_recent_images = delete_old_images(directory)
print("Most recent images:", most_recent_images)
