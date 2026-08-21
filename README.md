# Cistern Water Monitoring System

<p align="center">
  <img src="Photos/Device.png" alt="Device Exterior" width="45%">
  <img src="Photos/Internals.png" alt="Device Internals" width="45%">
</p>

A Raspberry Pi-based water level monitoring and notification system using the PiCamera and a Flask web interface. 

This project allows you to visually inspect the water level in your cistern remotely. It captures images using a Raspberry Pi camera module, provides a web gallery to view past captures, and can send alerts or requested images via Email and SMS text messages.

<p align="center">
  <img src="Photos/Example-Reading.jpg" alt="Example Cistern Reading" width="80%">
</p>

## Features

- **Automated Image Capture**: Takes pictures using the PiCamera2 library.
- **Web Interface (Flask)**: 
  - View a gallery of the most recent captures.
  - Check the available disk space on the Pi.
  - Update the Cron schedule directly from the UI.
  - Update notification contact details (email, phone, provider).
- **Email & SMS Notifications**: Sends the latest image directly to your email or as an MMS to your phone.
- **Configurable Scheduling**: Uses `python-crontab` to schedule automated picture taking at hourly, daily, weekly, or monthly intervals.
- **Hardware Integration**: Toggles LED lights (connected via GPIO pins) to illuminate the cistern while capturing images.
- **Queue/Retry System**: Includes an `emailRetry.py` script to queue and re-attempt sending emails if the network drops.

---

## Hardware Requirements

- **Raspberry Pi** (Running Debian 12 / Bookworm or newer)
- **Raspberry Pi Camera Module**
- **2x LEDs**: Connected to GPIO pins 27 and 22 (used as a flash to illuminate the dark cistern).

## Software Requirements

- Python 3.11+
- `picamera2`
- `Flask`
- `python-crontab`
- `RPi.GPIO`

---

## Setup Instructions

### 1. Clone the repository
Clone this project to your Raspberry Pi. It is designed to be placed in the `admin` user's home directory or another path you control.

```bash
git clone https://github.com/JamesFisher24/Cistern-Reader.git
cd Cistern
```

### 2. Configure Secrets
The application uses a `config.json` file to store sensitive credentials. A template is provided.

```bash
cp config.example.json config.json
nano config.json
```
**Required Configuration Keys**:
- `SMTP_EMAIL`: The Gmail address used to send alerts.
- `SMTP_PASSWORD`: An App Password generated from your Google Account.
- `FLASK_SECRET_KEY`: A random string for Flask session security.
- `SECONDARY_SMS_EMAIL`: An optional additional SMS email address (like `@tmomail.net`) that will receive text message notifications alongside the one configured in the UI.
- `CRON_USER`: The system user whose crontab will be managed by the application (default is `"admin"`).

### 3. Install Dependencies
Because this project is designed for Raspberry Pi OS (Debian 12 Bookworm), it must abide by PEP 668 externally managed environment rules. 

The easiest and safest way to install the required dependencies is via the system package manager:
```bash
sudo apt-get update
sudo apt-get install python3-flask python3-crontab python3-rpi.gpio
```

*(Note: `picamera2` is pre-installed on modern Raspberry Pi OS releases).*

If you prefer to use pip, ensure you are using a virtual environment or explicitly pass `--break-system-packages`.

### 4. Initialize Data Directories
The application requires directories to save the images. Ensure these exist:
```bash
mkdir -p website/static/photos
mkdir -p website/static/siteCpature
```

### 5. Running the Application
The web interface needs to run with root privileges (`sudo`) so it can read disk space properties and successfully update the cron jobs.

To start the server manually for testing:
```bash
sudo python3 main.py
```

To run it continuously in the background, it is recommended to run it via cron `@reboot` or set it up as a `systemd` service:
```bash
sudo crontab -e
# Add the following line:
# @reboot sudo /absolute/path/to/Cistern/main.py
```

---

## Project Structure

- `main.py`: Entry point for the Flask application.
- `capture.py`: The script executed by Cron to take a picture and email it out.
- `emailRetry.py`: Utility script to process and retry failed email sends stored in `emailQueue.json`.
- `config.json`: Environment and secret storage.
- `website/`: The Flask web application directory containing routes, templates, and utilities (`cistern_tools`).
