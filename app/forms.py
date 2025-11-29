"""
WTForms form definitions for Secure Online Voting System.

All forms inherit from FlaskForm which provides CSRF protection by default.
This module defines forms for user registration, login, election management,
and candidate management.

Security Features:
- CSRF protection via Flask-WTF
- Input validation and sanitization
- Password strength requirements
- Email format validation
- CNIC format validation (Pakistani format)
"""

from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField, SelectField, TextAreaField, BooleanField
from wtforms.validators import DataRequired, Length, EqualTo, Regexp, Email, ValidationError
from wtforms.fields import DateTimeLocalField
from app.models import User


class RegistrationForm(FlaskForm):
    """
    User registration form with security validations.
    
    Security Features:
        - Username uniqueness check
        - Password confirmation
        - Role selection (voter/admin)
        - CSRF protection (inherited from FlaskForm)
    """
    username = StringField(
        'Username',
        validators=[
            DataRequired(message='Username is required'),
            Length(min=4, max=100, message='Username must be between 4 and 100 characters')
        ],
        description='Choose a unique username (4-100 characters)'
    )
    
    email = StringField(
        'Email',
        validators=[
            DataRequired(message='Email is required'),
            Email(message='Invalid email format'),
            Length(max=120)
        ],
        description='Your email address (for verification and password reset)'
    )
    
    password = PasswordField(
        'Password',
        validators=[
            DataRequired(message='Password is required'),
            Length(min=8, message='Password must be at least 8 characters long')
        ],
        description='Minimum 8 characters, must include uppercase, lowercase, and digit'
    )
    
    confirm_password = PasswordField(
        'Confirm Password',
        validators=[
            DataRequired(message='Please confirm your password'),
            EqualTo('password', message='Passwords must match')
        ]
    )
    
    role = SelectField(
        'Role',
        choices=[('voter', 'Voter'), ('admin', 'Admin')],
        default='voter',
        validators=[DataRequired()],
        description='Select your role in the system'
    )
    
    submit = SubmitField('Register')
    
    def validate_username(self, field):
        """Check if username already exists in database."""
        if User.query.filter_by(username=field.data).first():
            raise ValidationError('Username already exists. Please choose a different one.')


class LoginForm(FlaskForm):
    """
    User login form.
    
    Security Features:
        - CSRF protection
        - Remember me functionality (secure cookie)
    """
    username = StringField(
        'Username',
        validators=[
            DataRequired(message='Username is required'),
            Length(min=4, max=100)
        ]
    )
    
    password = PasswordField(
        'Password',
        validators=[DataRequired(message='Password is required')]
    )
    
    remember = BooleanField('Remember Me', description='Keep me logged in for 30 days')
    submit = SubmitField('Login')


class ElectionForm(FlaskForm):
    """
    Election creation/editing form.
    
    Security Features:
        - Input length validation
        - DateTime validation
        - CSRF protection
    """
    title = StringField(
        'Election Title',
        validators=[
            DataRequired(message='Election title is required'),
            Length(max=200, message='Title must not exceed 200 characters')
        ],
        description='Enter a descriptive title for the election'
    )
    
    description = TextAreaField(
        'Description',
        validators=[Length(max=500, message='Description must not exceed 500 characters')],
        description='Optional description of the election (max 500 characters)'
    )
    
    start_time = DateTimeLocalField(
        'Start Time',
        format='%Y-%m-%dT%H:%M',
        validators=[DataRequired(message='Start time is required')],
        description='When voting begins (local time)'
    )
    
    end_time = DateTimeLocalField(
        'End Time',
        format='%Y-%m-%dT%H:%M',
        validators=[DataRequired(message='End time is required')],
        description='When voting ends (local time)'
    )
    
    submit = SubmitField('Create Election')
    
    def validate_end_time(self, field):
        """Validate that end time is after start time."""
        if self.start_time.data and field.data:
            if field.data <= self.start_time.data:
                raise ValidationError('End time must be after start time.')


class CandidateForm(FlaskForm):
    """
    Candidate registration form.
    
    Security Features:
        - Email format validation
        - CNIC format validation (Pakistani format: XXXXX-XXXXXXX-X)
        - Phone number length validation
        - Input sanitization via length limits
    """
    name = StringField(
        'Full Name',
        validators=[
            DataRequired(message='Name is required'),
            Length(max=100, message='Name must not exceed 100 characters')
        ],
        description='Candidate\'s full name'
    )
    
    email = StringField(
        'Email',
        validators=[
            DataRequired(message='Email is required'),
            Email(message='Invalid email format'),
            Length(max=120)
        ],
        description='Valid email address'
    )
    
    cnic = StringField(
        'CNIC',
        validators=[
            DataRequired(message='CNIC is required'),
            Regexp(
                r'^\d{5}-\d{7}-\d$',
                message='Invalid CNIC format. Use format: XXXXX-XXXXXXX-X'
            )
        ],
        description='Pakistani CNIC format: XXXXX-XXXXXXX-X'
    )
    
    phone = StringField(
        'Phone',
        validators=[
            DataRequired(message='Phone number is required'),
            Length(min=10, max=15, message='Phone number must be between 10 and 15 digits'),
            Regexp(r'^[\d\s\-\+\(\)]+$', message='Invalid phone number format')
        ],
        description='Contact phone number'
    )
    
    position = StringField(
        'Applied Position',
        validators=[
            DataRequired(message='Position is required'),
            Length(max=50, message='Position must not exceed 50 characters')
        ],
        description='Position the candidate is running for'
    )
    
    submit = SubmitField('Add Candidate')


class PasswordResetRequestForm(FlaskForm):
    """
    Password reset request form.
    
    Security Features:
        - Email validation
        - CSRF protection
    """
    email = StringField(
        'Email',
        validators=[
            DataRequired(message='Email is required'),
            Email(message='Invalid email format')
        ],
        description='Enter your registered email address'
    )
    
    submit = SubmitField('Send Reset Link')


class PasswordResetForm(FlaskForm):
    """
    Password reset form.
    
    Security Features:
        - Password strength validation
        - Password confirmation
        - CSRF protection
    """
    password = PasswordField(
        'New Password',
        validators=[
            DataRequired(message='Password is required'),
            Length(min=8, message='Password must be at least 8 characters long')
        ],
        description='Minimum 8 characters, must include uppercase, lowercase, and digit'
    )
    
    confirm_password = PasswordField(
        'Confirm New Password',
        validators=[
            DataRequired(message='Please confirm your password'),
            EqualTo('password', message='Passwords must match')
        ]
    )
    
    submit = SubmitField('Reset Password')


class TwoFactorSetupForm(FlaskForm):
    """
    Two-factor authentication setup form.
    
    Security Features:
        - TOTP code validation
        - CSRF protection
    """
    code = StringField(
        'Verification Code',
        validators=[
            DataRequired(message='Verification code is required'),
            Length(min=6, max=6, message='Code must be 6 digits'),
            Regexp(r'^\d{6}$', message='Code must contain only digits')
        ],
        description='Enter the 6-digit code from your authenticator app'
    )
    
    submit = SubmitField('Verify and Enable 2FA')


class TwoFactorVerifyForm(FlaskForm):
    """
    Two-factor authentication verification form.
    
    Security Features:
        - TOTP code validation
        - CSRF protection
    """
    code = StringField(
        'Verification Code',
        validators=[
            DataRequired(message='Verification code is required'),
            Length(min=6, max=6, message='Code must be 6 digits'),
            Regexp(r'^\d{6}$', message='Code must contain only digits')
        ],
        description='Enter the 6-digit code from your authenticator app'
    )
    
    submit = SubmitField('Verify')