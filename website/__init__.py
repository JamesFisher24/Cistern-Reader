from flask import Flask
import json
import os

def create_app():
    app = Flask(__name__)
    
    BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    config_path = os.path.join(BASE_DIR, 'config.json')
    secret_key = 'fallback_dev_key_change_me'
    
    if os.path.exists(config_path):
        with open(config_path, 'r') as f:
            try:
                config = json.load(f)
                secret_key = config.get('FLASK_SECRET_KEY', secret_key)
            except Exception as e:
                print(f"Error loading config.json: {e}")

    app.config['SECRET_KEY'] = secret_key
    from .views import views
    app.register_blueprint(views, url_prefix='/')
    return app