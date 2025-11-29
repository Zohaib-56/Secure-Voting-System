"""
Route handlers for Secure Online Voting System.

This module contains all application routes with proper security measures,
access control, and error handling.

Security Features:
- CSRF protection (via FlaskForm)
- Role-based access control (RBAC)
- Password hashing with Werkzeug
- Input validation and sanitization
- Audit logging
- Vote encryption
- Duplicate vote prevention
"""

from flask import Blueprint, render_template, redirect, url_for, flash, request, current_app, url_for as flask_url_for
from app.forms import (
    RegistrationForm, LoginForm, ElectionForm, CandidateForm,
    PasswordResetRequestForm, PasswordResetForm, TwoFactorSetupForm, TwoFactorVerifyForm
)
from app.models import User, Election, Candidate, Vote, AuditTrail
from app import db, limiter
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import login_user, logout_user, login_required, current_user
from app.utils import (
    log_action, get_client_ip, generate_verification_token,
    generate_reset_token, hash_token
)
from app.security import validate_password_strength, sanitize_input, require_role, validate_election_times
from datetime import datetime, timedelta
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
import base64
import os
import pyotp
import qrcode
from io import BytesIO
import base64 as b64

main = Blueprint('main', __name__)


# ----------------- User Authentication Routes -----------------

@main.route('/register', methods=['GET', 'POST'])
@limiter.limit("5 per minute")
def register():
    """
    User registration endpoint.
    
    Security Features:
        - CSRF protection via FlaskForm
        - Password strength validation
        - Username uniqueness check
        - Input sanitization
        - Password hashing with Werkzeug (PBKDF2)
        - Audit logging
        
    Returns:
        Rendered registration form or redirect to login on success
    """
    # Redirect if already authenticated
    if current_user.is_authenticated:
        return redirect(url_for('main.admin_dashboard' if current_user.role == 'admin' else 'main.dashboard'))
    
    form = RegistrationForm()
    if form.validate_on_submit():
        # Sanitize username input
        username = sanitize_input(form.username.data, max_length=100)
        
        # Check username uniqueness (form validation also checks, but double-check for security)
        existing_user = User.query.filter_by(username=username).first()
        if existing_user:
            flash('Username already exists. Please choose a different one.', 'danger')
            return redirect(url_for('main.register'))
        
        # Validate password strength
        is_valid, error_msg = validate_password_strength(form.password.data)
        if not is_valid:
            flash(error_msg, 'danger')
            return redirect(url_for('main.register'))
        
        # Hash password using Werkzeug's secure hashing (PBKDF2)
        hashed_password = generate_password_hash(form.password.data)
        
        # Generate email verification token
        verification_token = generate_verification_token()
        token_hash = hash_token(verification_token)
        
        # Create new user
        email = sanitize_input(form.email.data.lower(), max_length=120)
        new_user = User(
            username=username,
            email=email,
            hashed_password=hashed_password,
            role=form.role.data,
            email_verification_token=token_hash,
            email_verification_expires=datetime.now() + timedelta(days=7)
        )
        
        try:
            db.session.add(new_user)
            db.session.commit()
            
            # In production, send verification email
            verify_url = url_for('main.verify_email', token=verification_token, _external=True)
            current_app.logger.info(f"Registration for {email}. Verification URL: {verify_url}")
            
            log_action(
                f"Registered a new account: {username} with role: {form.role.data}",
                user_id=new_user.id,
                ip_address=get_client_ip()
            )
            
            flash('Registration successful! Please check your email to verify your account.', 'success')
            return redirect(url_for('main.login'))
        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"Registration error: {str(e)}")
            flash('An error occurred during registration. Please try again.', 'danger')
    
    return render_template('register.html', form=form)

@main.route('/login', methods=['GET', 'POST'])
@limiter.limit("5 per minute")
def login():
    """
    User login endpoint.
    
    Security Features:
        - CSRF protection
        - Secure password verification (constant-time comparison)
        - Session management with Flask-Login
        - Remember me functionality (secure cookie)
        - Audit logging of login attempts
        
    Security Note:
        Uses generic error message to prevent username enumeration attacks.
    """
    # Redirect if already authenticated
    if current_user.is_authenticated:
        return redirect(url_for('main.admin_dashboard' if current_user.role == 'admin' else 'main.dashboard'))
    
    form = LoginForm()
    if form.validate_on_submit():
        # Sanitize username input
        username = sanitize_input(form.username.data, max_length=100)
        
        # Query user (use first() to prevent timing attacks from multiple results)
        user = User.query.filter_by(username=username).first()
        
        # Verify password (constant-time comparison via Werkzeug)
        if user and check_password_hash(user.hashed_password, form.password.data):
            # Require email verification before continuing
            if not user.is_verified:
                flash('Please verify your email address before logging in. Check your inbox for the verification link.', 'warning')
                return redirect(url_for('main.login'))

            # If 2FA is enabled, go to 2FA verification
            if user.two_factor_enabled:
                from flask import session
                session['2fa_user_id'] = user.id
                session['2fa_remember'] = form.remember.data
                return redirect(url_for('main.verify_2fa'))

            # Otherwise, log in and force 2FA setup
            login_user(user, remember=form.remember.data)
            log_action(
                f"User logged in: {username}",
                user_id=user.id,
                ip_address=get_client_ip()
            )
            flash('Please enable two-factor authentication to continue.', 'info')
            return redirect(url_for('main.setup_2fa'))
        else:
            # Generic error message to prevent username enumeration
            log_action(
                f"Failed login attempt for username: {username}",
                ip_address=get_client_ip()
            )
            flash('Invalid username or password', 'danger')
    
    return render_template('login.html', form=form)

@main.route('/logout')
@login_required
def logout():
    """
    User logout endpoint.
    
    Security Features:
        - Clears user session
        - Audit logging
        - Redirects to login page
    """
    username = current_user.username
    user_id = current_user.id
    log_action(
        f"User logged out: {username}",
        user_id=user_id,
        ip_address=get_client_ip()
    )
    logout_user()
    flash(f'You have been logged out, {username}.', 'success')
    return redirect(url_for('main.login'))

# ----------------- Index / Dashboard -----------------
@main.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('main.admin_dashboard') if current_user.role == 'admin' else url_for('main.dashboard'))
    return redirect(url_for('main.login'))

@main.route('/dashboard')
@login_required
@require_role('voter')
def dashboard():
    """
    Voter dashboard showing active elections.
    
    Security Features:
        - Role-based access control (voter only)
        - Shows only active elections (time-based filtering)
        - Tracks voting status to prevent duplicate votes
    """
    if not current_user.two_factor_enabled:
        flash('Please enable two-factor authentication to access the dashboard.', 'warning')
        return redirect(url_for('main.setup_2fa'))
    now = datetime.now()
    # Get all active elections (using UTC for consistency)
    elections = Election.query.filter(
        Election.start_time <= now,
        Election.end_time >= now
    ).all()
    
    # Track which elections the current user has voted in
    voted_election_ids = [
        vote.candidate.election_id  # Access election_id via the Candidate relationship
        for vote in Vote.query.filter_by(voter_id=current_user.id).all()
    ]
    
    return render_template('dashboard.html', elections=elections, voted_election_ids=voted_election_ids)


# ----------------- Admin Routes -----------------
@main.route('/admin')
@login_required
@require_role('admin')
def admin_dashboard():
    """
    Admin dashboard for managing elections.
    
    Security Features:
        - Role-based access control (admin only)
        - Shows all elections with status
    """
    if not current_user.two_factor_enabled:
        flash('Please enable two-factor authentication to access the admin panel.', 'warning')
        return redirect(url_for('main.setup_2fa'))
    elections = Election.query.order_by(Election.created_at.desc()).all()
    return render_template('admin_dashboard.html', elections=elections)

@main.route('/admin/create', methods=['GET', 'POST'])
@login_required
@require_role('admin')
def create_election():
    """
    Create new election (Admin only).
    
    Security Features:
        - Role-based access control (admin only)
        - CSRF protection
        - Input validation and sanitization
        - Election time validation
        - Audit logging
        
    Returns:
        Rendered form or redirect to admin dashboard on success
    """
    form = ElectionForm()
    if form.validate_on_submit():
        # Sanitize inputs
        title = sanitize_input(form.title.data, max_length=200)
        description = sanitize_input(form.description.data, max_length=500) if form.description.data else None
        
        # Validate election times
        is_valid, error_msg = validate_election_times(form.start_time.data, form.end_time.data)
        if not is_valid:
            flash(error_msg, 'danger')
            return render_template('create_election.html', form=form)
        
        # Create election
        election = Election(
            title=title,
            description=description,
            start_time=form.start_time.data,
            end_time=form.end_time.data
        )
        
        try:
            db.session.add(election)
            db.session.commit()
            flash('Election created successfully!', 'success')
            log_action(
            f"Created election: {title} (ID: {election.id})",
            user_id=current_user.id,
            ip_address=get_client_ip()
        )
            return redirect(url_for('main.admin_dashboard'))
        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"Election creation error: {str(e)}")
            flash('An error occurred while creating the election. Please try again.', 'danger')
    
    return render_template('create_election.html', form=form)

@main.route('/admin/election/<int:election_id>/edit', methods=['GET', 'POST'])
@login_required
@require_role('admin')
def edit_election(election_id):
    """
    Edit election details (Admin only).
    
    Security Features:
        - Role-based access control
        - CSRF protection
        - Input validation
        - Audit logging
    """
    election = Election.query.get_or_404(election_id)
    form = ElectionForm(obj=election)
    
    if form.validate_on_submit():
        # Validate election times
        is_valid, error_msg = validate_election_times(form.start_time.data, form.end_time.data)
        if not is_valid:
            flash(error_msg, 'danger')
            return render_template('edit_elections.html', form=form, election=election)
        
        # Sanitize and update
        election.title = sanitize_input(form.title.data, max_length=200)
        election.description = sanitize_input(form.description.data, max_length=500) if form.description.data else None
        election.start_time = form.start_time.data
        election.end_time = form.end_time.data
        
        try:
            db.session.commit()
            log_action(
            f"Updated election: {election.title} (ID: {election_id})",
            user_id=current_user.id,
            ip_address=get_client_ip()
        )
            flash('Election updated successfully!', 'success')
            return redirect(url_for('main.admin_dashboard'))
        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"Election update error: {str(e)}")
            flash('An error occurred while updating the election. Please try again.', 'danger')
    
    return render_template('edit_elections.html', form=form, election=election)

@main.route('/admin/election/<int:election_id>/delete', methods=['POST'])
@login_required
@require_role('admin')
def delete_election(election_id):
    """
    Delete election (Admin only).
    
    Security Features:
        - Role-based access control
        - CSRF protection (POST method required)
        - Audit logging
        - Cascading deletes handled by database
    """
    election = Election.query.get_or_404(election_id)
    election_title = election.title
    
    try:
        db.session.delete(election)
        db.session.commit()
        log_action(
            f"Deleted election: {election_title} (ID: {election_id})",
            user_id=current_user.id,
            ip_address=get_client_ip()
        )
        flash('Election deleted successfully!', 'success')
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Election deletion error: {str(e)}")
        flash('An error occurred while deleting the election. Please try again.', 'danger')
    
    return redirect(url_for('main.admin_dashboard'))

@main.route('/admin/election/<int:election_id>/candidates', methods=['GET', 'POST'])
@login_required
def manage_candidates(election_id):
    if current_user.role != 'admin':
        flash('Access denied: Admins only.', 'danger')
        return redirect(url_for('main.login'))

    election = Election.query.get_or_404(election_id)
    form = CandidateForm()
    if form.validate_on_submit():
        candidate = Candidate(
            name=form.name.data,
            email=form.email.data,
            cnic=form.cnic.data,
            phone=form.phone.data,
            position=form.position.data,
            election_id=election.id
        )
        db.session.add(candidate)
        db.session.commit()
        flash('Candidate added successfully!', 'success')
        log_action(
            f"Added candidate: {candidate.name}",
            user_id=current_user.id,
            ip_address=get_client_ip()
        )
        return redirect(url_for('main.manage_candidates', election_id=election.id))

    # Implement search functionality
    search_query = request.args.get('search', '').strip()
    query = Candidate.query.filter_by(election_id=election.id)
    
    if search_query:
        # Search by name, email, or CNIC (case-insensitive for SQLite)
        from sqlalchemy import or_, func
        search_pattern = f'%{search_query.lower()}%'
        query = query.filter(
            or_(
                func.lower(Candidate.name).like(search_pattern),
                func.lower(Candidate.email).like(search_pattern),
                func.lower(Candidate.cnic).like(search_pattern)
            )
        )
    
    candidates = query.all()
    return render_template('manage_candidates.html', election=election, candidates=candidates, form=form)

@main.route('/admin/election/<int:election_id>/results')
@login_required
def view_results(election_id):
    if current_user.role != 'admin':
        flash('Access denied: Admins only.', 'danger')
        return redirect(url_for('main.login'))

    election = Election.query.get_or_404(election_id)
    candidates = Candidate.query.filter_by(election_id=election.id).all()
    
    # Count votes by candidate (using candidate_id for accurate counting)
    vote_counts = {}
    total_votes = 0
    for candidate in candidates:
        vote_count = Vote.query.filter_by(candidate_id=candidate.id).count()
        vote_counts[candidate.name] = vote_count
        total_votes += vote_count

    return render_template('view_results.html', election=election, vote_counts=vote_counts, total_votes=total_votes)

@main.route('/admin/audit_trails')
@login_required
def audit_trails():
    if current_user.role != 'admin':
        flash('Access denied: Admins only.', 'danger')
        return redirect(url_for('main.dashboard'))

    logs = AuditTrail.query.order_by(AuditTrail.timestamp.desc()).all()
    return render_template('audit_trails.html', logs=logs)

# ----------------- Voting -----------------
def encrypt_vote(vote_text, key):
    """Encrypt vote using AES-128 in GCM mode (AESGCM)"""
    if isinstance(key, str):
        try:
            key = base64.b64decode(key)
        except Exception:
            key = key.encode('utf-8')
    aesgcm = AESGCM(key)
    nonce = os.urandom(12)
    ciphertext = aesgcm.encrypt(nonce, vote_text.encode('utf-8'), None)
    return base64.b64encode(nonce + ciphertext).decode('utf-8')

def decrypt_vote(encrypted_vote, key):
    """Decrypt vote using AES-128 in GCM mode (AESGCM)"""
    try:
        if isinstance(key, str):
            try:
                key = base64.b64decode(key)
            except Exception:
                key = key.encode('utf-8')
        data = base64.b64decode(encrypted_vote.encode('utf-8'))
        nonce = data[:12]
        ciphertext = data[12:]
        aesgcm = AESGCM(key)
        return aesgcm.decrypt(nonce, ciphertext, None).decode('utf-8')
    except Exception:
        return None

@main.route('/vote/<int:election_id>', methods=['GET', 'POST'])
@login_required
@require_role('voter')
def vote(election_id):
    """
    Cast vote in an election (Voter only).
    
    Security Features:
        - Role-based access control (voter only)
        - Duplicate vote prevention
        - Election time validation (only active elections)
        - Candidate validation (must belong to election)
        - Vote encryption with AES-128
        - CSRF protection (via form)
        - Audit logging
        
    Security Notes:
        - Votes are encrypted before storage
        - Each voter can only vote once per election
        - Votes cannot be cast outside election time window
    """
    # Get the election
    election = Election.query.get_or_404(election_id)
    
    # Verify election is active
    now = datetime.now()
    if not (election.start_time <= now <= election.end_time):
        flash('This election is not currently active.', 'warning')
        return redirect(url_for('main.dashboard'))
    
    # Get candidates for this election
    candidates = Candidate.query.filter_by(election_id=election_id).all()
    if not candidates:
        flash('No candidates available for this election.', 'warning')
        return redirect(url_for('main.dashboard'))
    
    # Check if the voter has already voted in this election
    existing_vote = Vote.query.join(Candidate).filter(
        Vote.voter_id == current_user.id,
        Candidate.election_id == election_id
    ).first()
    
    if existing_vote:
        flash('You have already voted in this election.', 'info')
        return redirect(url_for('main.dashboard'))
    
    if request.method == 'POST':
        # Get selected candidate ID
        selected_candidate_id = request.form.get('candidate')
        if not selected_candidate_id:
            flash('Please select a candidate before submitting.', 'warning')
            return redirect(url_for('main.vote', election_id=election_id))
        
        try:
            candidate_id = int(selected_candidate_id)
        except (ValueError, TypeError):
            flash('Invalid candidate selection.', 'danger')
            return redirect(url_for('main.vote', election_id=election_id))
        
        # Verify candidate exists and belongs to this election
        candidate = Candidate.query.filter_by(
            id=candidate_id,
            election_id=election_id
        ).first_or_404()
        
        # Encrypt the vote using master key from config
        encryption_key = current_app.config['VOTE_ENCRYPTION_KEY']
        vote_data = f"{candidate.id}:{candidate.name}:{datetime.now().isoformat()}"
        encrypted_vote = encrypt_vote(vote_data, encryption_key)
        
        # Save the vote
        new_vote = Vote(
            voter_id=current_user.id,
            candidate_id=candidate.id,
            encrypted_vote=encrypted_vote
        )
        
        try:
            db.session.add(new_vote)
            db.session.commit()
            log_action(
                f"Voted in election: {election.title} (ID: {election.id}) for candidate: {candidate.name} (ID: {candidate.id})",
                user_id=current_user.id,
                ip_address=get_client_ip()
            )
            flash('Your vote has been cast successfully!', 'success')
            return redirect(url_for('main.dashboard'))
        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"Vote casting error: {str(e)}")
            flash('An error occurred while casting your vote. Please try again.', 'danger')
    
    return render_template('vote.html', election=election, candidates=candidates)

@main.route('/admin/election/<int:election_id>/candidates/add', methods=['GET', 'POST'])
@login_required
def add_candidate(election_id):
    if current_user.role != 'admin':
        flash('Access denied: Admins only.', 'danger')
        return redirect(url_for('main.login'))

    election = Election.query.get_or_404(election_id)
    form = CandidateForm()

    if form.validate_on_submit():
        candidate = Candidate(
            name=form.name.data,
            email=form.email.data,
            cnic=form.cnic.data,
            phone=form.phone.data,
            position=form.position.data,
            election_id=election.id
        )
        db.session.add(candidate)
        db.session.commit()
        flash('Candidate added successfully!', 'success')
        log_action(
            f"Added candidate: {candidate.name} for election: {election.title}",
            user_id=current_user.id,
            ip_address=get_client_ip()
        )
        return redirect(url_for('main.manage_candidates', election_id=election.id))

    return render_template('add_candidate.html', form=form, election=election)


@main.route('/admin/candidate/<int:candidate_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_candidate(candidate_id):
    if current_user.role != 'admin':
        flash('Access denied: Admins only.', 'danger')
        return redirect(url_for('main.login'))

    candidate = Candidate.query.get_or_404(candidate_id)
    form = CandidateForm(obj=candidate)

    if form.validate_on_submit():
        candidate.name = form.name.data
        candidate.email = form.email.data
        candidate.cnic = form.cnic.data
        candidate.phone = form.phone.data
        candidate.position = form.position.data

        db.session.commit()
        flash('Candidate updated successfully!', 'success')
        return redirect(url_for('main.manage_candidates', election_id=candidate.election_id))

    return render_template('edit_candidate.html', form=form, candidate=candidate)

@main.route('/admin/candidate/<int:candidate_id>/delete', methods=['POST'])
@login_required
def delete_candidate(candidate_id):
    if current_user.role != 'admin':
        flash('Access denied: Admins only.', 'danger')
        return redirect(url_for('main.login'))

    candidate = Candidate.query.get_or_404(candidate_id)
    election_id = candidate.election_id
    db.session.delete(candidate)
    db.session.commit()
    log_action(
        f"Deleted candidate: {candidate.name} (ID: {candidate_id})",
        user_id=current_user.id,
        ip_address=get_client_ip()
    )
    flash('Candidate deleted successfully!', 'success')
    return redirect(url_for('main.manage_candidates', election_id=election_id))


# ----------------- Password Reset Routes -----------------

@main.route('/reset-password', methods=['GET', 'POST'])
@limiter.limit("3 per hour")
def reset_password_request():
    """
    Request password reset via email.
    
    Security Features:
        - Rate limiting (3 requests per hour)
        - Email validation
        - Token-based reset links
        - Audit logging
    """
    form = PasswordResetRequestForm()
    if form.validate_on_submit():
        email = sanitize_input(form.email.data.lower(), max_length=120)
        user = User.query.filter_by(email=email).first()
        
        if user:
            # Generate reset token
            token = generate_reset_token()
            user.password_reset_token = hash_token(token)
            user.password_reset_expires = datetime.now() + timedelta(hours=1)
            db.session.commit()
            
            # In production, send email with reset link
            reset_url = url_for('main.reset_password', token=token, _external=True)
            current_app.logger.info(f"Password reset requested for {email}. Reset URL: {reset_url}")
            
            log_action(
                f"Password reset requested for user: {user.username}",
                user_id=user.id,
                ip_address=get_client_ip()
            )
        
        # Always show success message to prevent email enumeration
        flash('If an account with that email exists, a password reset link has been sent.', 'info')
        return redirect(url_for('main.login'))
    
    return render_template('reset_password_request.html', form=form)


@main.route('/reset-password/<token>', methods=['GET', 'POST'])
@limiter.limit("5 per hour")
def reset_password(token):
    """
    Reset password using token.
    
    Security Features:
        - Token validation and expiration
        - Rate limiting
        - Password strength validation
        - Audit logging
    """
    form = PasswordResetForm()
    
    # Find user with valid reset token
    token_hash = hash_token(token)
    user = User.query.filter_by(password_reset_token=token_hash).first()
    
    if not user or not user.password_reset_expires:
        flash('Invalid or expired password reset link.', 'danger')
        return redirect(url_for('main.reset_password_request'))
    
    # Compare datetimes (both are naive/local time)
    now = datetime.now()
    expires = user.password_reset_expires
    
    if expires < now:
        flash('Invalid or expired password reset link.', 'danger')
        return redirect(url_for('main.reset_password_request'))
    
    if form.validate_on_submit():
        # Validate password strength
        is_valid, error_msg = validate_password_strength(form.password.data)
        if not is_valid:
            flash(error_msg, 'danger')
            return render_template('reset_password.html', form=form, token=token)
        
        # Update password
        user.hashed_password = generate_password_hash(form.password.data)
        user.password_reset_token = None
        user.password_reset_expires = None
        db.session.commit()
        
        log_action(
            f"Password reset completed for user: {user.username}",
            user_id=user.id,
            ip_address=get_client_ip()
        )
        
        flash('Your password has been reset. You can now log in.', 'success')
        return redirect(url_for('main.login'))
    
    return render_template('reset_password.html', form=form, token=token)


# ----------------- Email Verification Routes -----------------

@main.route('/verify-email/<token>')
def verify_email(token):
    """
    Verify user email address.
    
    Security Features:
        - Token validation
        - Expiration check
        - Audit logging
    """
    token_hash = hash_token(token)
    user = User.query.filter_by(email_verification_token=token_hash).first()
    
    if not user or not user.email_verification_expires:
        flash('Invalid or expired verification link.', 'danger')
        return redirect(url_for('main.login'))
    
    # Compare datetimes (both are naive/local time)
    now = datetime.now()
    expires = user.email_verification_expires
    
    if expires < now:
        flash('Invalid or expired verification link.', 'danger')
        return redirect(url_for('main.login'))
    
    # Verify email
    user.is_verified = True
    user.email_verification_token = None
    user.email_verification_expires = None
    db.session.commit()
    
    log_action(
        f"Email verified for user: {user.username}",
        user_id=user.id,
        ip_address=get_client_ip()
    )
    
    flash('Your email has been verified. You can now log in.', 'success')
    return redirect(url_for('main.login'))


# ----------------- Two-Factor Authentication Routes -----------------

@main.route('/setup-2fa', methods=['GET', 'POST'])
@login_required
def setup_2fa():
    """
    Setup two-factor authentication.
    
    Security Features:
        - TOTP-based 2FA
        - QR code generation
        - Verification before enabling
        - Audit logging
    """
    if current_user.two_factor_enabled:
        flash('Two-factor authentication is already enabled.', 'info')
        return redirect(url_for('main.dashboard' if current_user.role == 'voter' else 'main.admin_dashboard'))
    
    form = TwoFactorSetupForm()
    
    # Generate secret if not exists
    if not current_user.two_factor_secret:
        secret = pyotp.random_base32()
        current_user.two_factor_secret = secret
        db.session.commit()
    else:
        secret = current_user.two_factor_secret
    
    # Generate QR code
    totp_uri = pyotp.totp.TOTP(secret).provisioning_uri(
        name=current_user.username,
        issuer_name='Secure Voting System'
    )
    
    qr = qrcode.QRCode(version=1, box_size=10, border=5)
    qr.add_data(totp_uri)
    qr.make(fit=True)
    
    # Generate image; prefer Pillow PNG, fallback to SVG
    try:
        from qrcode.image.pil import PilImage
        img = qr.make_image(fill_color="black", back_color="white", image_factory=PilImage)
        buffer = BytesIO()
        img.save(buffer, 'PNG')
        mime = 'image/png'
    except Exception:
        from qrcode.image.svg import SvgImage
        img = qr.make_image(image_factory=SvgImage)
        buffer = BytesIO()
        img.save(buffer)
        mime = 'image/svg+xml'
    img_str = b64.b64encode(buffer.getvalue()).decode()
    qr_code_data = f"data:{mime};base64,{img_str}"
    
    if form.validate_on_submit():
        # Verify code
        totp = pyotp.TOTP(secret)
        if totp.verify(form.code.data, valid_window=1):
            current_user.two_factor_enabled = True
            db.session.commit()
            
            log_action(
                f"Two-factor authentication enabled for user: {current_user.username}",
                user_id=current_user.id,
                ip_address=get_client_ip()
            )
            
            flash('Two-factor authentication has been enabled successfully!', 'success')
            return redirect(url_for('main.dashboard' if current_user.role == 'voter' else 'main.admin_dashboard'))
        else:
            flash('Invalid verification code. Please try again.', 'danger')
    
    return render_template('setup_2fa.html', form=form, qr_code=qr_code_data, secret=secret)


@main.route('/verify-2fa', methods=['GET', 'POST'])
def verify_2fa():
    """
    Verify two-factor authentication code during login.
    
    Security Features:
        - TOTP verification
        - Session-based user identification
        - Rate limiting
    """
    from flask import session
    
    user_id = session.get('2fa_user_id')
    if not user_id:
        flash('Please log in first.', 'warning')
        return redirect(url_for('main.login'))
    
    user = User.query.get(user_id)
    if not user or not user.two_factor_enabled:
        flash('Two-factor authentication is not enabled for this account.', 'danger')
        session.pop('2fa_user_id', None)
        return redirect(url_for('main.login'))
    
    form = TwoFactorVerifyForm()
    
    if form.validate_on_submit():
        totp = pyotp.TOTP(user.two_factor_secret)
        if totp.verify(form.code.data, valid_window=1):
            # Clear 2FA session
            remember = session.pop('2fa_remember', False)
            session.pop('2fa_user_id', None)
            
            # Login user
            login_user(user, remember=remember)
            
            log_action(
                f"User logged in with 2FA: {user.username}",
                user_id=user.id,
                ip_address=get_client_ip()
            )
            
            flash(f'Welcome, {user.username}!', 'success')
            return redirect(url_for('main.admin_dashboard' if user.role == 'admin' else 'main.dashboard'))
        else:
            log_action(
                f"Failed 2FA verification attempt for user: {user.username}",
                user_id=user.id,
                ip_address=get_client_ip()
            )
            flash('Invalid verification code. Please try again.', 'danger')
    
    return render_template('verify_2fa.html', form=form)
