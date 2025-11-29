"""
Security utilities and helpers for the Secure Online Voting System.

This module provides security-related functions including:
- Password validation and strength checking
- Input sanitization
- Security headers middleware
- Rate limiting helpers
"""

import re
from flask import current_app, request, make_response
from functools import wraps
from flask_login import current_user

def validate_password_strength(password):
    """
    Validate password strength according to configured policy.
    
    Args:
        password (str): Password to validate
        
    Returns:
        tuple: (is_valid: bool, error_message: str)
        
    Security Note:
        Enforces minimum length and complexity requirements to prevent
        weak password attacks.
    """
    config = current_app.config
    
    # Check minimum length
    if len(password) < config.get('PASSWORD_MIN_LENGTH', 8):
        return False, f"Password must be at least {config.get('PASSWORD_MIN_LENGTH', 8)} characters long"
    
    # Check for uppercase
    if config.get('PASSWORD_REQUIRE_UPPERCASE', True):
        if not re.search(r'[A-Z]', password):
            return False, "Password must contain at least one uppercase letter"
    
    # Check for lowercase
    if config.get('PASSWORD_REQUIRE_LOWERCASE', True):
        if not re.search(r'[a-z]', password):
            return False, "Password must contain at least one lowercase letter"
    
    # Check for digit
    if config.get('PASSWORD_REQUIRE_DIGIT', True):
        if not re.search(r'\d', password):
            return False, "Password must contain at least one digit"
    
    # Check for special character (optional)
    if config.get('PASSWORD_REQUIRE_SPECIAL', False):
        if not re.search(r'[!@#$%^&*(),.?":{}|<>]', password):
            return False, "Password must contain at least one special character"
    
    return True, ""


def sanitize_input(text, max_length=None):
    """
    Sanitize user input to prevent XSS and injection attacks.
    
    Args:
        text (str): Input text to sanitize
        max_length (int, optional): Maximum allowed length
        
    Returns:
        str: Sanitized text
        
    Security Note:
        This is a basic sanitization. For production, consider using
        libraries like bleach for HTML sanitization.
    """
    if not text:
        return ""
    
    # Remove null bytes
    text = text.replace('\x00', '')
    
    # Trim whitespace
    text = text.strip()
    
    # Enforce max length
    if max_length:
        text = text[:max_length]
    
    return text


def add_security_headers(response):
    """
    Add security headers to HTTP response.
    
    Args:
        response: Flask response object
        
    Returns:
        Flask response object with security headers
        
    Security Headers:
        - X-Content-Type-Options: Prevents MIME type sniffing
        - X-Frame-Options: Prevents clickjacking
        - X-XSS-Protection: Enables XSS filter (legacy browsers)
        - Content-Security-Policy: Restricts resource loading
        - Strict-Transport-Security: Forces HTTPS (if enabled)
    """
    if not current_app.config.get('SECURITY_HEADERS_ENABLED', True):
        return response
    
    # Prevent MIME type sniffing
    response.headers['X-Content-Type-Options'] = 'nosniff'
    
    # Prevent clickjacking
    response.headers['X-Frame-Options'] = 'SAMEORIGIN'
    
    # Enable XSS filter (for legacy browsers)
    response.headers['X-XSS-Protection'] = '1; mode=block'
    
    # Content Security Policy (adjust as needed for your app)
    csp = (
        "default-src 'self'; "
        "script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
        "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net https://fonts.googleapis.com; "
        "img-src 'self' data:; "
        "font-src 'self' https://cdn.jsdelivr.net https://fonts.gstatic.com; "
        "connect-src 'self';"
    )
    response.headers['Content-Security-Policy'] = csp
    
    # Strict Transport Security (only in production with HTTPS)
    if current_app.config.get('SESSION_COOKIE_SECURE', False):
        response.headers['Strict-Transport-Security'] = 'max-age=31536000; includeSubDomains'
    
    return response


def require_role(role):
    """
    Decorator to require a specific user role.
    
    Args:
        role (str): Required role ('admin' or 'voter')
        
    Returns:
        Decorator function
        
    Security Note:
        Provides role-based access control (RBAC) for route protection.
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated:
                from flask import flash, redirect, url_for
                flash('Please log in to access this page.', 'warning')
                return redirect(url_for('main.login'))
            
            if current_user.role != role:
                from flask import flash, redirect, url_for
                flash('Access denied: Insufficient permissions.', 'danger')
                return redirect(url_for('main.dashboard' if current_user.role == 'voter' else 'main.admin_dashboard'))
            
            return f(*args, **kwargs)
        return decorated_function
    return decorator


def validate_election_times(start_time, end_time):
    """
    Validate that election times are logical.
    
    Args:
        start_time: Election start datetime
        end_time: Election end datetime
        
    Returns:
        tuple: (is_valid: bool, error_message: str)
    """
    if end_time <= start_time:
        return False, "End time must be after start time"
    
    # Optional: Check if election is too far in the future
    from datetime import datetime, timedelta
    max_future_days = 365
    if start_time > datetime.now() + timedelta(days=max_future_days):
        return False, f"Election cannot be scheduled more than {max_future_days} days in advance"
    
    return True, ""

