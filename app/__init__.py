from flask import Flask
from flask_caching import Cache
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy
from dotenv import load_dotenv
import os

db = SQLAlchemy()
cache = Cache()

def create_app():
    # ✅ Load environment variables from .env
    load_dotenv()

    app = Flask(__name__, instance_relative_config=True)
    CORS(app)

    # ✅ Database Configuration
    # Fix: use the correct env variable name
    app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('SQLALCHEMY_DATABASE_URL')
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    # ✅ Flask-Caching Configuration
    app.config['CACHE_TYPE'] = os.getenv('CACHE_TYPE', 'RedisCache')
    app.config['CACHE_REDIS_URL'] = os.getenv('CACHE_REDIS_URL', 'redis://127.0.0.1:6379/0')
    app.config['CACHE_REDIS_PORT'] = os.getenv('CACHE_REDIS_PORT', 6379)
    app.config['CACHE_DEFAULT_TIMEOUT'] = int(os.getenv('CACHE_DEFAULT_TIMEOUT', 3600))

    # Initialize extensions
    db.init_app(app)
    cache.init_app(app)

    # ✅ Register blueprints
    from app.routes import sentiment_bp
    app.register_blueprint(sentiment_bp, url_prefix='/api/sentiment')

    return app