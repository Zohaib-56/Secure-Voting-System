"""
Application entry point for Secure Online Voting System.

This script initializes the Flask application and creates database tables.
For production deployment, use a WSGI server like Gunicorn.

Usage:
    Development: python run.py
    Production: gunicorn -w 4 -b 0.0.0.0:5000 run:app
"""

from app import create_app, db
import os

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    # python-dotenv not installed, skip loading .env file
    pass

# Create app instance (loads config from FLASK_ENV or defaults to 'default')
app = create_app()

# Create database tables if they don't exist
with app.app_context():
    # Uncomment the line below to reset the database (WARNING: Deletes all data)
    # db.drop_all()
    db.create_all()
    print("Database tables created successfully.")

if __name__ == '__main__':
    # Get debug mode from environment or config
    debug_mode = os.environ.get('FLASK_DEBUG', 'False').lower() == 'true'
    
    # Run development server
    # In production, use a WSGI server like Gunicorn
    app.run(
        debug=debug_mode,
        host='0.0.0.0',
        port=int(os.environ.get('PORT', 5000))
    )
