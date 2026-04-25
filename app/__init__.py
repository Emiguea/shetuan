from flask import Flask, request, make_response
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_wtf.csrf import CSRFProtect
from config import config
import html
import re

db = SQLAlchemy()
login_manager = LoginManager()
login_manager.login_view = 'auth.login'
login_manager.login_message = '请先登录以访问此页面。'
csrf = CSRFProtect()

def sanitize_html(text):
    if text is None:
        return None
    text = str(text)
    text = html.escape(text)
    return text

def sanitize_input(text):
    if text is None:
        return None
    text = str(text)
    text = re.sub(r'<script[^>]*>.*?</script>', '', text, flags=re.IGNORECASE | re.DOTALL)
    text = re.sub(r'javascript:', '', text, flags=re.IGNORECASE)
    text = re.sub(r'on\w+=', '', text, flags=re.IGNORECASE)
    return text

def add_security_headers(app):
    @app.after_request
    def after_request(response):
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['X-Frame-Options'] = 'SAMEORIGIN'
        response.headers['X-XSS-Protection'] = '1; mode=block'
        response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
        
        csp_directives = [
            "default-src 'self'",
            "script-src 'self' https://cdn.jsdelivr.net",
            "style-src 'self' https://cdn.jsdelivr.net 'unsafe-inline'",
            "font-src 'self' https://cdn.jsdelivr.net",
            "img-src 'self' data: https:",
            "connect-src 'self'",
            "object-src 'none'",
            "base-uri 'self'",
            "form-action 'self'",
            "frame-ancestors 'self'"
        ]
        response.headers['Content-Security-Policy'] = '; '.join(csp_directives)
        
        return response

def create_app(config_name='default'):
    app = Flask(__name__)
    app.config.from_object(config[config_name])
    config[config_name].init_app(app)

    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)
    
    add_security_headers(app)
    
    @app.before_request
    def validate_request():
        if request.method == 'POST':
            for key, value in request.form.items():
                if isinstance(value, str):
                    if '<script' in value.lower() or 'javascript:' in value.lower():
                        app.logger.warning(f'Potential XSS detected in field: {key}')

    from app.main import main as main_blueprint
    app.register_blueprint(main_blueprint)

    from app.auth import auth as auth_blueprint
    app.register_blueprint(auth_blueprint, url_prefix='/auth')

    from app.clubs import clubs as clubs_blueprint
    app.register_blueprint(clubs_blueprint, url_prefix='/clubs')

    from app.members import members as members_blueprint
    app.register_blueprint(members_blueprint, url_prefix='/members')

    from app.events import events as events_blueprint
    app.register_blueprint(events_blueprint, url_prefix='/events')

    from app.finances import finances as finances_blueprint
    app.register_blueprint(finances_blueprint, url_prefix='/finances')

    from app.credits import credits as credits_blueprint
    app.register_blueprint(credits_blueprint, url_prefix='/credits')

    return app

from app import models

@login_manager.user_loader
def load_user(user_id):
    return models.User.query.get(int(user_id))
