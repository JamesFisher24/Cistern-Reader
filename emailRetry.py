#!/usr/bin/python3

from website import cistern_tools
import os
import json

json_file_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'emailQueue.json')
remaining_emails = [] # This will hold emails that fail to send
changes_made = False

try:
    # 1. READ the file
    if os.path.exists(json_file_path):
        with open(json_file_path, 'r') as file:
            try:
                email_list = json.load(file)
            except json.JSONDecodeError:
                email_list = []
    else:
        email_list = []

    print(f"Found {len(email_list)} emails in queue.\n")

    # 2. PROCESS the list
    for entry in email_list:
        recipients = entry.get('recipients')
        subject = entry.get('subject')
        body = entry.get('body')
        filepath = entry.get('filepath')
        
        # Handle None filepath
        if filepath is None:
            filepath = ''

        success = False
        
        if recipients:
            try:
                # Capture the return value
                print(recipients, subject, body, filepath)
                result = cistern_tools.send_email(recipients, subject, body, filepath)
                print(result)
                # Check if result is exactly 1
                if result == 1:
                    print(f"Email sent successfully. Removing from queue.")
                    success = True
                    changes_made = True
                else:
                    print(f"Send returned {result} (not 1). Keeping in queue.")
            except Exception as e:
                print(f"Exception while sending: {e}")
        else:
            print("Invalid entry (no recipients). Removing from queue.")
            changes_made = True # We count removing bad data as a change
            success = True # Treat as "handled" so we don't save bad data back

        # If it FAILED, we keep it in the list to try again later
        if not success:
            remaining_emails.append(entry)

    # 3. WRITE the updates back to the file
    # Only write if we actually processed something to avoid unnecessary file access
    if changes_made:
        with open(json_file_path, 'w') as file:
            json.dump(remaining_emails, file, indent=4)
        print("Queue file updated.")
    else:
        print("No successful sends. Queue unchanged.")

except Exception as e:
    print(f"Global Error: {e}")
