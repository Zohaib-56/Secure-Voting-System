from flask import Blueprint, render_template, redirect, url_for, flash, request
from app.forms import RegistrationForm, LoginForm, ElectionForm, CandidateForm
from app.models import User, Election, Candidate, Vote, AuditTrail
from app import db
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import login_user, logout_user, login_required, current_user
from app.utils import log_action
from datetime import datetime
from Crypto.Cipher import AES
import base64
import os

main = Blueprint('main', __name__)

# ----------------- User Routes -----------------
@main.route('/register', methods=['GET', 'POST'])
def register():
    form = RegistrationForm()
    if form.validate_on_submit():
        existing_user = User.query.filter_by(username=form.username.data).first()
        if existing_user:
            flash('Username already exists. Please choose a different one.', 'danger')
            return redirect(url_for('main.register'))

        hashed_password = generate_password_hash(form.password.data)
        new_user = User(
            username=form.username.data,
            hashed_password=hashed_password,
            role=form.role.data
        )
        db.session.add(new_user)
        db.session.commit()

        flash('Registration successful! You can now log in.', 'success')
        log_action(f"Registered a new account: {form.username.data}")
        return redirect(url_for('main.login'))

    return render_template('register.html', form=form)

@main.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('main.admin_dashboard') if current_user.role == 'admin' else url_for('main.dashboard'))

    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        if user and check_password_hash(user.hashed_password, form.password.data):
            login_user(user, remember=form.remember.data)
            flash(f'Welcome, {user.username}!', 'success')
            return redirect(url_for('main.admin_dashboard') if user.role == 'admin' else url_for('main.dashboard'))
        else:
            flash('Invalid username or password', 'danger')
    return render_template('login.html', form=form)

@main.route('/logout')
@login_required
def logout():
    username = current_user.username
    logout_user()
    flash(f'You have been logged out, {username}.', 'success')
    return redirect(url_for('main.login'))

# ----------------- Index / Dashboard -----------------
@main.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('main.admin_dashboard') if current_user.role == 'admin' else url_for('main.dashboard'))
    return redirect(url_for('main.login'))

from flask import flash, redirect, url_for, render_template
from flask_login import login_required, current_user
from datetime import datetime
from app.models import Election, Vote, Candidate

@main.route('/dashboard')
@login_required
def dashboard():
    if current_user.role != 'voter':
        flash('Access denied: Only voters can access the dashboard.', 'danger')
        return redirect(url_for('main.login'))

    now = datetime.utcnow()
    # Get all active elections
    elections = Election.query.filter(Election.start_time <= now, Election.end_time >= now).all()

    # Track which elections the current user has voted in
    voted_election_ids = [
        vote.candidate.election_id  # Access election_id via the Candidate relationship
        for vote in Vote.query.filter_by(voter_id=current_user.id).all()
    ]

    return render_template('dashboard.html', elections=elections, voted_election_ids=voted_election_ids)


# ----------------- Admin Routes -----------------
@main.route('/admin')
@login_required
def admin_dashboard():
    if current_user.role != 'admin':
        flash('Access denied: Admins only.', 'danger')
        return redirect(url_for('main.login'))

    elections = Election.query.all()
    return render_template('admin_dashboard.html', elections=elections)

@main.route('/admin/create', methods=['GET', 'POST'])
@login_required
def create_election():
    if current_user.role != 'admin':
        flash('Access denied: Admins only.', 'danger')
        return redirect(url_for('main.login'))

    form = ElectionForm()
    if form.validate_on_submit():
        election = Election(
            title=form.title.data,
            description=form.description.data,
            start_time=form.start_time.data,
            end_time=form.end_time.data
        )
        db.session.add(election)
        db.session.commit()
        flash('Election created successfully!', 'success')
        log_action(f"Created election: {election.title}")
        return redirect(url_for('main.admin_dashboard'))

    return render_template('create_election.html', form=form)

@main.route('/admin/election/<int:election_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_election(election_id):
    if current_user.role != 'admin':
        flash('Access denied: Admins only.', 'danger')
        return redirect(url_for('main.dashboard'))

    election = Election.query.get_or_404(election_id)
    form = ElectionForm(obj=election)

    if form.validate_on_submit():
        election.title = form.title.data
        election.description = form.description.data
        election.start_time = form.start_time.data
        election.end_time = form.end_time.data
        #election.is_active = form.is_active.data
        db.session.commit()
        flash('Election updated successfully!', 'success')
        return redirect(url_for('main.admin_dashboard'))  # redirect to admin dashboard

    return render_template('edit_elections.html', form=form, election=election)

@main.route('/admin/election/<int:election_id>/delete', methods=['POST'])
@login_required
def delete_election(election_id):
    if current_user.role != 'admin':
        flash('Access denied: Admins only.', 'danger')
        return redirect(url_for('main.dashboard'))

    election = Election.query.get_or_404(election_id)
    db.session.delete(election)
    db.session.commit()
    flash('Election deleted successfully!', 'success')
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
            election_id=election.id
        )
        db.session.add(candidate)
        db.session.commit()
        flash('Candidate added successfully!', 'success')
        log_action(f"Added candidate: {candidate.name}")
        return redirect(url_for('main.manage_candidates', election_id=election.id))

    candidates = Candidate.query.filter_by(election_id=election.id).all()
    return render_template('manage_candidates.html', election=election, candidates=candidates, form=form)

@main.route('/admin/election/<int:election_id>/results')
@login_required
def view_results(election_id):
    if current_user.role != 'admin':
        flash('Access denied: Admins only.', 'danger')
        return redirect(url_for('main.login'))

    election = Election.query.get_or_404(election_id)
    candidates = Candidate.query.filter_by(election_id=election.id).all()
    votes = {c.name: [v.encrypted_vote for v in Vote.query.filter_by(candidate_id=c.id).all()] for c in candidates}

    return render_template('view_results.html', election=election, votes=votes)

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
    cipher = AES.new(key, AES.MODE_EAX)
    ciphertext, tag = cipher.encrypt_and_digest(vote_text.encode('utf-8'))
    return base64.b64encode(cipher.nonce + tag + ciphertext).decode('utf-8')

@main.route('/vote/<int:election_id>', methods=['GET', 'POST'])
@login_required
def vote(election_id):
    if current_user.role != 'voter':
        flash('Access denied: Only voters can vote.', 'danger')
        return redirect(url_for('main.login'))

    # Get the election and its candidates
    election = Election.query.get_or_404(election_id)
    candidates = Candidate.query.filter_by(election_id=election_id).all()

    # Check if the voter has already voted in this election
    existing_vote = Vote.query.join(Candidate).filter(
        Vote.voter_id == current_user.id,
        Candidate.election_id == election_id
    ).first()

    if existing_vote:
        flash('You have already voted in this election.', 'info')
        return redirect(url_for('main.dashboard'))

    if request.method == 'POST':
        selected_candidate_id = request.form.get('candidate')
        if not selected_candidate_id:
            flash('Please select a candidate before submitting.', 'warning')
            return redirect(url_for('main.vote', election_id=election_id))

        candidate = Candidate.query.get_or_404(int(selected_candidate_id))

        # Encrypt the vote
        key = os.urandom(16)
        encrypted_vote = encrypt_vote(candidate.name, key)

        # Save the vote
        new_vote = Vote(
            voter_id=current_user.id,
            candidate_id=candidate.id,
            encrypted_vote=encrypted_vote
        )
        db.session.add(new_vote)
        db.session.commit()

        log_action(f"Voted in election: {election.title} for candidate: {candidate.name}")
        flash('Your vote has been cast successfully!', 'success')
        return redirect(url_for('main.dashboard'))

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
        log_action(f"Added candidate: {candidate.name} for election: {election.title}")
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
    flash('Candidate deleted successfully!', 'success')
    return redirect(url_for('main.manage_candidates', election_id=election_id))
