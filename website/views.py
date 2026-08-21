from flask import Blueprint, render_template, request, Response, redirect, url_for, send_from_directory, jsonify, flash
from .cistern_tools import *
import os
from picamera2 import Picamera2
import time
from datetime import datetime
import subprocess

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

views = Blueprint('views', __name__)

@views.route('/gallery')
def gallery():
    image_dir = os.path.join(BASE_DIR, 'website', 'static', 'photos')
    images = []
    if os.path.exists(image_dir):
        images = [{'filename': f, 'name': os.path.splitext(f)[0]} for f in os.listdir(image_dir) if os.path.isfile(os.path.join(image_dir, f))]
        images = sorted(images, key=lambda x: x['name'], reverse=True)

    return render_template('gallery.html', images=images)

@views.route('/delete-image/<filename>', methods=['POST'])
def delete_image(filename):
    image_dir = os.path.join(BASE_DIR, 'website', 'static', 'photos')
    filename = os.path.basename(filename)
    file_path = os.path.join(image_dir, filename)
    
    if os.path.exists(file_path) and os.path.isfile(file_path):
        try:
            os.remove(file_path)
            flash("Image deleted successfully.", category="success")
        except Exception as e:
            flash(f"Error deleting image: {e}", category="error")
    else:
        flash("Image not found.", category="error")
        
    return redirect(url_for('views.gallery'))

@views.route('/config', methods=['GET', 'POST'])
def config():
    email_path = os.path.join(BASE_DIR, 'email.txt')
    phone_path = os.path.join(BASE_DIR, 'phone.txt')
    schedule_path = os.path.join(BASE_DIR, 'schedule.txt')

    if request.method == 'POST':
        try:
            schedule = request.form['schedule']
            minute = request.form.get('minute', '0')
            hour = request.form.get('hour', '0')
            day_of_month = request.form.get('day_of_month', '0')
            day_of_week = request.form.get('day_of_week', '0')
            if minute == "":
                minute = 0
            if hour == "":
                hour = 0
            if day_of_month == "":
                day_of_month = 1
            
            if schedule == 'hourly':
                print(minute)
                cron_job = f'{minute} * * * *'
            elif schedule == 'daily':
                cron_job = f'{minute} {hour} * * *'
            elif schedule == 'weekly':
                cron_job = f'{minute} {hour} * * {day_of_week}'
            elif schedule == 'monthly':
                cron_job = f'{minute} {hour} {day_of_month} * *'

            set_cron(cron_job)
        except:
            email = request.form.get('email', "")
            phone = request.form.get('phone', "").replace('-','')
            with open(email_path, 'w') as file:
                file.write(email)
            with open(phone_path, 'w') as file:
                file.write(phone)
            print(email)
            print(phone)

    current_email = ""
    if os.path.exists(email_path):
        with open(email_path, 'r') as file:
            current_email = file.read()
            
    current_phone = ""
    if os.path.exists(phone_path):
        with open(phone_path, 'r') as file:
            current_phone = file.read()
            print(current_phone)

    cron_string = "* * * * *"
    if os.path.exists(schedule_path):
        with open(schedule_path, 'r') as file:
            cron_string = file.read()

    cron_parts = parse_cron_string(cron_string)
    return render_template('config.html', cron_parts=cron_parts, phone=current_phone, email=current_email)

@views.route('/',methods=['GET','POST'])
def home():
    space = get_available_space()
    email_path = os.path.join(BASE_DIR, 'email.txt')
    capture_dir = os.path.join(BASE_DIR, 'website', 'static', 'siteCpature')
    
    if request.method == 'POST':
        address = ""
        if os.path.exists(email_path):
            with open(email_path, 'r') as file:
                address = file.read()
        
        files = []
        if os.path.exists(capture_dir):
            files = [f for f in os.listdir(capture_dir) if f.endswith('.jpg')]
            
        if files and address:
            response = send_email([address], 'Requested Water Reading', "Here is your requested water reading.", os.path.join(capture_dir, files[0]))
            if response == 1:
                flash("Email sent successfully!", category='success')
            else:
                flash(f"ERROR: {response}", category='error')
        else:
            flash("ERROR: Missing email or image capture.", category='error')
            
    return render_template('index.html', storage_space=space)


IMAGE_DIR = os.path.join(BASE_DIR, 'website', 'static', 'siteCpature')
os.makedirs(IMAGE_DIR, exist_ok=True)

def capture_image():
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    image_path = os.path.join(IMAGE_DIR, f'{timestamp}.jpg')
    
    picam2 = None
    retries = 5
    set_led(1)
    picam2 = Picamera2()
    config = picam2.create_still_configuration()
    picam2.configure(config)
    picam2.start()
    picam2.capture_file(image_path)
    picam2.stop()
    set_led(0)
    picam2.close()
    
    return image_path


@views.route('/capture_image')
def capture_image_endpoint():
    # Safely clear the directory
    if os.path.exists(IMAGE_DIR):
        for f in os.listdir(IMAGE_DIR):
            file_path = os.path.join(IMAGE_DIR, f)
            if os.path.isfile(file_path):
                try:
                    os.remove(file_path)
                except Exception as e:
                    print(f"Error removing file {file_path}: {e}")

    try:
        image_path = capture_image()
        image_filename = os.path.basename(image_path)
        return jsonify({'image_filename': image_filename})
    except Exception as e:
        print(f"Error capturing image: {e}")
        return jsonify({'error': str(e)}), 500

@views.route('/images/<filename>')
def serve_image(filename):
    return send_from_directory(IMAGE_DIR, filename)

@views.route('/mobile-provider', methods=['GET','POST'])
def mobile_provider():
    gateway_path = os.path.join(BASE_DIR, 'mobile_gateway.txt')
    if request.method == 'POST':
        try:
            new = request.form['Provider']
            with open(gateway_path, 'w') as file:
                file.write(new)
            flash('Updated!', category='success')
        except Exception as e:
            flash(f'ERROR: {e}', category='error')

    provider = ""
    if os.path.exists(gateway_path):
        with open(gateway_path, 'r') as file:
            provider = file.read().strip()
            
    log(provider)
    return render_template('mobile-provider.html', provider=provider)
