from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField, SelectField, TextAreaField, BooleanField
from wtforms.validators import DataRequired, Length, EqualTo, Regexp

class RegistrationForm(FlaskForm):
    username = StringField(
        'Username',
        validators=[DataRequired(), Length(min=4, max=100)]
    )
    password = PasswordField(
        'Password',
        validators=[DataRequired(), Length(min=6)]
    )
    confirm_password = PasswordField(
        'Confirm Password',
        validators=[DataRequired(), EqualTo('password')]
    )
    role = SelectField(
        'Role',
        choices=[('voter', 'Voter'), ('admin', 'Admin')],
        default='voter'
    )
    submit = SubmitField('Register')

from wtforms.validators import Email  # optional if you want email validation

class LoginForm(FlaskForm):
    username = StringField(
        'Username',
        validators=[DataRequired(), Length(min=4, max=100)]
    )
    password = PasswordField(
        'Password',
        validators=[DataRequired(), Length(min=6)]
    )
    remember = BooleanField('Remember Me')
    submit = SubmitField('Login')

from wtforms.fields import DateTimeLocalField

class ElectionForm(FlaskForm):
    title = StringField('Election Title', validators=[DataRequired(), Length(max=200)])
    description = TextAreaField('Description', validators=[Length(max=500)])
    start_time = DateTimeLocalField('Start Time', format='%Y-%m-%dT%H:%M', validators=[DataRequired()])
    end_time = DateTimeLocalField('End Time', format='%Y-%m-%dT%H:%M', validators=[DataRequired()])
    is_active = BooleanField('Is Active')
    submit = SubmitField('Create Election')

class CandidateForm(FlaskForm):
    name = StringField('Full Name', validators=[DataRequired(), Length(max=100)])
    email = StringField('Email', validators=[DataRequired(), Email()])
    cnic = StringField('CNIC', validators=[DataRequired(), Regexp(r'^\d{5}-\d{7}-\d$', message="Invalid CNIC format")])
    phone = StringField('Phone', validators=[DataRequired(), Length(min=10, max=15)])
    position = StringField('Applied Position', validators=[DataRequired(), Length(max=50)])
    submit = SubmitField('Add Candidate')
