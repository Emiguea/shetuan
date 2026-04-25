from datetime import datetime
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from app import db

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(128))
    real_name = db.Column(db.String(64))
    student_id = db.Column(db.String(20))
    phone = db.Column(db.String(20))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    memberships = db.relationship('Membership', backref='user', lazy='dynamic',
                                   foreign_keys='Membership.user_id')
    managed_clubs = db.relationship('Club', backref='president', lazy='dynamic',
                                    foreign_keys='Club.president_id')
    created_announcements = db.relationship('Announcement', backref='author', lazy='dynamic')
    created_recruitments = db.relationship('Recruitment', backref='author', lazy='dynamic')
    event_registrations = db.relationship('EventRegistration', backref='user', lazy='dynamic')
    expense_records = db.relationship('Expense', backref='recorder', lazy='dynamic')
    budget_approvals = db.relationship('Budget', backref='approver', lazy='dynamic',
                                        foreign_keys='Budget.approver_id')
    budget_submissions = db.relationship('Budget', backref='submitted_by', lazy='dynamic',
                                          foreign_keys='Budget.submitted_by_id')
    credit_records = db.relationship('CreditRecord', backref='user', lazy='dynamic')
    second_classroom_submissions = db.relationship('SecondClassroomSubmission', backref='user', lazy='dynamic')
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def get_role_in_club(self, club_id):
        membership = Membership.query.filter_by(
            user_id=self.id, club_id=club_id, status='approved'
        ).first()
        return membership.role if membership else None
    
    def is_club_president(self, club_id):
        club = Club.query.get(club_id)
        return club and club.president_id == self.id
    
    def has_club_permission(self, club_id, permission):
        if self.is_club_president(club_id):
            return True
        role = self.get_role_in_club(club_id)
        if role == 'admin':
            return True
        if role == 'member' and permission in ['view', 'register_event']:
            return True
        return False

class Club(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(128), unique=True, nullable=False)
    description = db.Column(db.Text)
    category = db.Column(db.String(64))
    president_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(20), default='active')
    
    memberships = db.relationship('Membership', backref='club', lazy='dynamic',
                                   foreign_keys='Membership.club_id')
    announcements = db.relationship('Announcement', backref='club', lazy='dynamic')
    recruitments = db.relationship('Recruitment', backref='club', lazy='dynamic')
    events = db.relationship('Event', backref='club', lazy='dynamic')
    expenses = db.relationship('Expense', backref='club', lazy='dynamic')
    budgets = db.relationship('Budget', backref='club', lazy='dynamic')
    
    def get_member_count(self):
        return self.memberships.filter_by(status='approved').count()

class Membership(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    club_id = db.Column(db.Integer, db.ForeignKey('club.id'), nullable=False)
    role = db.Column(db.String(20), default='member')
    status = db.Column(db.String(20), default='pending')
    joined_at = db.Column(db.DateTime, default=datetime.utcnow)
    approved_at = db.Column(db.DateTime)
    approved_by = db.Column(db.Integer, db.ForeignKey('user.id'))
    
    __table_args__ = (db.UniqueConstraint('user_id', 'club_id'), )

class Announcement(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(256), nullable=False)
    content = db.Column(db.Text, nullable=False)
    club_id = db.Column(db.Integer, db.ForeignKey('club.id'), nullable=False)
    author_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    is_pinned = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    status = db.Column(db.String(20), default='published')

class Recruitment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(256), nullable=False)
    description = db.Column(db.Text, nullable=False)
    requirements = db.Column(db.Text)
    positions = db.Column(db.Text)
    club_id = db.Column(db.Integer, db.ForeignKey('club.id'), nullable=False)
    author_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    start_date = db.Column(db.DateTime, default=datetime.utcnow)
    end_date = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(20), default='active')

class CreditType(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(64), unique=True, nullable=False)
    description = db.Column(db.Text)
    credit_rule = db.Column(db.Text, nullable=False)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    events = db.relationship('Event', backref='credit_type', lazy='dynamic')
    credit_records = db.relationship('CreditRecord', backref='credit_type', lazy='dynamic')

class Event(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(256), nullable=False)
    description = db.Column(db.Text)
    club_id = db.Column(db.Integer, db.ForeignKey('club.id'), nullable=False)
    organizer_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    location = db.Column(db.String(256))
    start_time = db.Column(db.DateTime)
    end_time = db.Column(db.DateTime)
    max_participants = db.Column(db.Integer)
    registration_deadline = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(20), default='planned')
    results = db.Column(db.Text)
    credit_type_id = db.Column(db.Integer, db.ForeignKey('credit_type.id'))
    base_credits = db.Column(db.Float, default=0)
    credit_per_hour = db.Column(db.Float, default=0)
    min_credits = db.Column(db.Float, default=0)
    max_credits = db.Column(db.Float)
    requires_check_in_out = db.Column(db.Boolean, default=True)
    
    registrations = db.relationship('EventRegistration', backref='event', lazy='dynamic')
    credit_records = db.relationship('CreditRecord', backref='event', lazy='dynamic')

class EventRegistration(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    event_id = db.Column(db.Integer, db.ForeignKey('event.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    registered_at = db.Column(db.DateTime, default=datetime.utcnow)
    checked_in = db.Column(db.Boolean, default=False)
    checked_in_at = db.Column(db.DateTime)
    checked_out = db.Column(db.Boolean, default=False)
    checked_out_at = db.Column(db.DateTime)
    actual_hours = db.Column(db.Float)
    status = db.Column(db.String(20), default='registered')
    
    __table_args__ = (db.UniqueConstraint('event_id', 'user_id'), )
    credit_records = db.relationship('CreditRecord', backref='registration', lazy='dynamic')

class CreditRecord(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    event_id = db.Column(db.Integer, db.ForeignKey('event.id'), nullable=False)
    registration_id = db.Column(db.Integer, db.ForeignKey('event_registration.id'))
    credit_type_id = db.Column(db.Integer, db.ForeignKey('credit_type.id'))
    credits_earned = db.Column(db.Float, nullable=False)
    attendance_hours = db.Column(db.Float)
    check_in_at = db.Column(db.DateTime)
    check_out_at = db.Column(db.DateTime)
    status = db.Column(db.String(20), default='pending')
    submitted_to_second_classroom = db.Column(db.Boolean, default=False)
    submitted_at = db.Column(db.DateTime)
    second_classroom_reference = db.Column(db.String(128))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    __table_args__ = (db.UniqueConstraint('user_id', 'event_id'), )

class SecondClassroomSubmission(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    credit_record_id = db.Column(db.Integer, db.ForeignKey('credit_record.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    event_id = db.Column(db.Integer, db.ForeignKey('event.id'), nullable=False)
    student_id = db.Column(db.String(20))
    real_name = db.Column(db.String(64))
    credits_earned = db.Column(db.Float, nullable=False)
    attendance_hours = db.Column(db.Float)
    credit_type_name = db.Column(db.String(64))
    event_title = db.Column(db.String(256))
    event_date = db.Column(db.DateTime)
    submission_status = db.Column(db.String(20), default='pending')
    submission_message = db.Column(db.Text)
    external_reference = db.Column(db.String(128))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class Expense(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    club_id = db.Column(db.Integer, db.ForeignKey('club.id'), nullable=False)
    type = db.Column(db.String(20), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    description = db.Column(db.String(256))
    category = db.Column(db.String(64))
    date = db.Column(db.DateTime, default=datetime.utcnow)
    recorded_by = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    receipt_url = db.Column(db.String(256))

class Budget(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    club_id = db.Column(db.Integer, db.ForeignKey('club.id'), nullable=False)
    title = db.Column(db.String(256), nullable=False)
    description = db.Column(db.Text)
    total_amount = db.Column(db.Float, nullable=False)
    items = db.Column(db.Text)
    submitted_by_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    submitted_at = db.Column(db.DateTime, default=datetime.utcnow)
    approver_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    approved_at = db.Column(db.DateTime)
    status = db.Column(db.String(20), default='pending')
    comments = db.Column(db.Text)
