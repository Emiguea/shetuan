from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from config import config

db = SQLAlchemy()
login_manager = LoginManager()
login_manager.login_view = 'auth.login'
login_manager.login_message = '请先登录以访问此页面。'

def create_app(config_name='default'):
    app = Flask(__name__)
    app.config.from_object(config[config_name])
    config[config_name].init_app(app)

    db.init_app(app)
    login_manager.init_app(app)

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

    return app

from app import models

@login_manager.user_loader
def load_user(user_id):
    return models.User.query.get(int(user_id))
