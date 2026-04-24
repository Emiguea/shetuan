from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app.models import Club, Membership, Announcement, Event

main = Blueprint('main', __name__)

@main.route('/')
@main.route('/index')
def index():
    if current_user.is_authenticated:
        user_clubs = Membership.query.filter_by(
            user_id=current_user.id, status='approved'
        ).all()
        
        club_ids = [m.club_id for m in user_clubs]
        recent_announcements = Announcement.query.filter(
            Announcement.club_id.in_(club_ids),
            Announcement.status == 'published'
        ).order_by(Announcement.created_at.desc()).limit(5).all()
        
        upcoming_events = Event.query.filter(
            Event.club_id.in_(club_ids),
            Event.status.in_(['planned', 'active'])
        ).order_by(Event.start_time).limit(5).all()
        
        return render_template('dashboard.html', 
                             user_clubs=user_clubs,
                             recent_announcements=recent_announcements,
                             upcoming_events=upcoming_events)
    
    public_clubs = Club.query.filter_by(status='active').limit(6).all()
    return render_template('index.html', clubs=public_clubs)

@main.route('/dashboard')
@login_required
def dashboard():
    return redirect(url_for('main.index'))
