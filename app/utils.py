"""
Utility functions for Secure Online Voting System.

This module provides helper functions for logging, token generation,
and other utility operations.
"""

from app.models import AuditTrail, db
from flask_login import current_user
from flask import request
from datetime import datetime, timedelta
import secrets
import hashlib


def log_action(action_desc, user_id=None, ip_address=None, user_agent=None):
    """
    Log an action performed by a user with IP address and user agent.
    
    Args:
        action_desc (str): Description of the action
        user_id (int, optional): User ID (defaults to current_user.id)
        ip_address (str, optional): IP address (defaults to request.remote_addr)
        user_agent (str, optional): User agent (defaults to request.user_agent.string)
    
    Security Note:
        IP addresses are logged for security auditing and fraud detection.
    """
    # Get user ID
    if user_id is None:
        if current_user.is_authenticated:
            user_id = current_user.id
        else:
            user_id = None  # Anonymous action
    
    # Get IP address
    if ip_address is None:
        ip_address = get_client_ip()
    
    # Get user agent
    if user_agent is None:
        user_agent = request.user_agent.string if request else None
    
    # Create audit log entry
    log = AuditTrail(
        user_id=user_id if user_id else 0,  # 0 for anonymous actions
        action=action_desc,
        ip_address=ip_address,
        user_agent=user_agent,
        timestamp=datetime.now()
    )
    db.session.add(log)
    db.session.commit()


def get_client_ip():
    """
    Get the client's IP address from request headers.
    
    Returns:
        str: Client IP address
        
    Security Note:
        Checks X-Forwarded-For header for proxied requests.
    """
    if request:
        # Check for forwarded IP (when behind proxy/load balancer)
        if request.headers.get('X-Forwarded-For'):
            # Take the first IP in the chain
            return request.headers.get('X-Forwarded-For').split(',')[0].strip()
        elif request.headers.get('X-Real-IP'):
            return request.headers.get('X-Real-IP')
        else:
            return request.remote_addr or '127.0.0.1'
    return '127.0.0.1'


def generate_verification_token():
    """
    Generate a secure random token for email verification.
    
    Returns:
        str: Base64-encoded random token
    """
    return secrets.token_urlsafe(32)


def generate_reset_token():
    """
    Generate a secure random token for password reset.
    
    Returns:
        str: Base64-encoded random token
    """
    return secrets.token_urlsafe(32)


def hash_token(token):
    """
    Hash a token for secure storage.
    
    Args:
        token (str): Token to hash
        
    Returns:
        str: SHA-256 hash of the token
    """
    return hashlib.sha256(token.encode()).hexdigest()
