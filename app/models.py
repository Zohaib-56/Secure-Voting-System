"""
Database models for Secure Online Voting System.

This module defines all database models using SQLAlchemy ORM.
Models include User, Election, Candidate, Vote, and AuditTrail.

Security Considerations:
- Passwords are stored as hashes (never plaintext)
- Foreign key relationships ensure data integrity
- Timestamps use UTC for consistency
"""

from . import db
from datetime import datetime
from flask_login import UserMixin


class User(db.Model, UserMixin):
    """
    User model for authentication and authorization.
    
    Attributes:
        id: Primary key
        username: Unique username (4-100 characters)
        email: User email address (for verification and password reset)
        hashed_password: PBKDF2 hashed password
        role: User role ('admin' or 'voter')
        is_verified: Email verification status
        email_verification_token: Token for email verification
        email_verification_expires: Expiration time for verification token
        password_reset_token: Token for password reset
        password_reset_expires: Expiration time for reset token
        two_factor_secret: TOTP secret for 2FA (encrypted)
        two_factor_enabled: Whether 2FA is enabled
        created_at: Account creation timestamp (local time)
    
    Security Notes:
        - Passwords are hashed using Werkzeug's PBKDF2
        - Username must be unique
        - Role determines access permissions
        - Email verification required for account activation
        - 2FA optional but recommended for admins
    """
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=True)
    hashed_password = db.Column(db.String(200), nullable=False)
    role = db.Column(db.String(10), nullable=False)
    is_verified = db.Column(db.Boolean, default=False)
    email_verification_token = db.Column(db.String(100), nullable=True)
    email_verification_expires = db.Column(db.DateTime, nullable=True)
    password_reset_token = db.Column(db.String(100), nullable=True)
    password_reset_expires = db.Column(db.DateTime, nullable=True)
    two_factor_secret = db.Column(db.String(200), nullable=True)
    two_factor_enabled = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.now)

class Election(db.Model):
    """
    Election model representing a voting event.
    
    Attributes:
        id: Primary key
        title: Election title (max 200 characters)
        description: Optional election description
        start_time: When voting begins (local time)
        end_time: When voting ends (local time)
        created_at: Election creation timestamp (local time)
        candidates: Relationship to Candidate model
    
    Properties:
        is_active: Returns True if current time is within voting window
    
    Security Notes:
        - Time-based access control via is_active property
        - Cascading deletes remove associated candidates and votes
    """
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    start_time = db.Column(db.DateTime, nullable=False)
    end_time = db.Column(db.DateTime, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.now)
    candidates = db.relationship('Candidate', backref='election', lazy=True, cascade='all, delete-orphan')
    
    @property
    def is_active(self):
        """
        Check if election is currently active.
        
        Returns:
            bool: True if current time is between start_time and end_time
        """
        now = datetime.now()
        return self.start_time <= now <= self.end_time


class Candidate(db.Model):
    """
    Candidate model representing a person running in an election.
    
    Attributes:
        id: Primary key
        name: Candidate's full name (max 100 characters)
        email: Contact email address
        cnic: Pakistani CNIC number (format: XXXXX-XXXXXXX-X)
        phone: Contact phone number
        position: Position candidate is running for
        election_id: Foreign key to Election model
        votes: Relationship to Vote model
    
    Security Notes:
        - CNIC format validated via form validation
        - Email format validated
        - Belongs to exactly one election
    """
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120))
    cnic = db.Column(db.String(15))
    phone = db.Column(db.String(20))
    position = db.Column(db.String(50))
    election_id = db.Column(db.Integer, db.ForeignKey('election.id', ondelete='CASCADE'), nullable=False)

class Vote(db.Model):
    """
    Vote model representing a cast vote.
    
    Attributes:
        id: Primary key
        voter_id: Foreign key to User model (who voted)
        candidate_id: Foreign key to Candidate model (voted for)
        encrypted_vote: AES-128 encrypted vote data
        timestamp: When vote was cast (local time)
        candidate: Relationship to Candidate model
    
    Security Notes:
        - Votes are encrypted before storage (AES-128)
        - One vote per user per election (enforced in routes)
        - Timestamp recorded for audit purposes
        - Encrypted data includes candidate ID, name, and timestamp
    """
    id = db.Column(db.Integer, primary_key=True)
    voter_id = db.Column(db.Integer, db.ForeignKey('user.id', ondelete='CASCADE'), nullable=False)
    candidate_id = db.Column(db.Integer, db.ForeignKey('candidate.id', ondelete='CASCADE'), nullable=False)
    encrypted_vote = db.Column(db.Text, nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.now)
    candidate = db.relationship('Candidate', backref='votes')
    
    # Note: One vote per user per election is enforced at the application level
    # in the vote() route handler

class AuditTrail(db.Model):
    """
    AuditTrail model for logging system actions.
    
    Attributes:
        id: Primary key
        user_id: Foreign key to User model (who performed action)
        action: Description of the action performed
        ip_address: IP address of the user (for security auditing)
        user_agent: Browser/user agent string
        timestamp: When action occurred (local time)
        user: Relationship to User model
    
    Security Notes:
        - All critical actions are logged
        - IP addresses logged for security auditing
        - Timestamps use local time
        - Used for security auditing and compliance
        - Retention period configurable (default: 365 days)
    """
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id', ondelete='CASCADE'), nullable=False)
    action = db.Column(db.String(255), nullable=False)
    ip_address = db.Column(db.String(45), nullable=True)  # IPv6 max length
    user_agent = db.Column(db.String(255), nullable=True)
    timestamp = db.Column(db.DateTime, default=datetime.now)
    user = db.relationship('User', backref='audit_trails')

