"""
Application factory for Secure Online Voting System.

This module initializes the Flask application with proper security configurations,
database setup, and route registration.

Security Features:
- CSRF protection via Flask-WTF
- Secure session configuration
- Security headers middleware
- Password hashing with Werkzeug
- Vote encryption with AES-128
"""

from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_limiter import Limiter
from flask_wtf.csrf import CSRFProtect
from flask_limiter.util import get_remote_address
import os
from config import config

# Initialize extensions
db = SQLAlchemy()
login_manager = LoginManager()
limiter = Limiter(key_func=get_remote_address)
csrf = CSRFProtect()
from app.models import User


@login_manager.user_loader
def load_user(user_id):
    """
    Load user from database for Flask-Login session management.
    
    Security Note:
        This function is called by Flask-Login to reload the user object
        from the user ID stored in the session.
    """
    return User.query.get(int(user_id))


def create_app(config_name=None):
    """
    Application factory pattern for creating Flask app instances.
    
    Args:
        config_name (str, optional): Configuration name ('development', 'production', 'testing').
                                     Defaults to 'default' or FLASK_ENV environment variable.
    
    Returns:
        Flask: Configured Flask application instance
        
    Security Configuration:
        - Loads configuration from config.py
        - Sets up secure session cookies
        - Configures vote encryption key
        - Registers security headers middleware
    """
    app = Flask(__name__)
    
    # Load configuration
    config_name = config_name or os.environ.get('FLASK_ENV', 'default')
    app.config.from_object(config[config_name])
    
    # Setup vote encryption key
    if 'VOTE_ENCRYPTION_KEY' in os.environ:
        # Use environment variable if set (should be base64 encoded 16-byte key)
        import base64
        app.config['VOTE_ENCRYPTION_KEY'] = base64.b64decode(os.environ['VOTE_ENCRYPTION_KEY'])
    else:
        # Generate a consistent key derived from SECRET_KEY
        # In production, always use environment variable
        from hashlib import sha256
        app.config['VOTE_ENCRYPTION_KEY'] = sha256(app.config['SECRET_KEY'].encode()).digest()[:16]
    
    # Initialize extensions
    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = 'main.login'
    login_manager.session_protection = 'strong'  # Strong session protection
    csrf.init_app(app)
    
    # Initialize rate limiter
    limiter.init_app(app)
    if not app.config.get('RATELIMIT_ENABLED', True):
        limiter.enabled = False
    
    # Register security headers middleware
    @app.after_request
    def set_security_headers(response):
        """Add security headers to all responses."""
        from app.security import add_security_headers
        return add_security_headers(response)
    
    # Register error handlers
    @app.errorhandler(404)
    def not_found_error(error):
        """Handle 404 errors."""
        from flask import render_template
        return render_template('errors/404.html'), 404
    
    @app.errorhandler(500)
    def internal_error(error):
        """Handle 500 errors."""
        db.session.rollback()
        from flask import render_template
        return render_template('errors/500.html'), 500
    
    # Import and register routes
    from app import routes
    app.register_blueprint(routes.main)
    
    # Import models to register with SQLAlchemy
    from app import models
    
    return app
