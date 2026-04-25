from flask import Blueprint, render_template, redirect, url_for, flash, request, abort
from flask_login import login_required, current_user
from datetime import datetime
from app import db
from app.models import Club, Event, EventRegistration, User, Membership, CreditType
from app.security import (
    validate_event_title, validate_event_location, validate_event_description,
    validate_event_results, validate_max_participants,
    sanitize_text
)

events = Blueprint('events', __name__)

@events.route('/<int:club_id>')
def list(club_id):
    club = Club.query.get_or_404(club_id)
    
    status_filter = request.args.get('status', '')
    
    query = Event.query.filter_by(club_id=club_id)
    
    if status_filter:
        query = query.filter_by(status=status_filter)
    
    events = query.order_by(Event.start_time.desc()).all()
    
    user_role = None
    user_registrations = {}
    if current_user.is_authenticated:
        user_role = current_user.get_role_in_club(club_id)
        registrations = EventRegistration.query.filter_by(
            user_id=current_user.id
        ).all()
        user_registrations = {reg.event_id: reg for reg in registrations}
    
    return render_template('events/list.html', club=club, events=events,
                          status_filter=status_filter, user_role=user_role,
                          user_registrations=user_registrations)

@events.route('/<int:club_id>/create', methods=['GET', 'POST'])
@login_required
def create(club_id):
    club = Club.query.get_or_404(club_id)
    
    if not current_user.has_club_permission(club_id, 'manage_events'):
        abort(403)
    
    credit_types = CreditType.query.filter_by(is_active=True).all()
    
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        description = request.form.get('description', '').strip()
        location = request.form.get('location', '').strip()
        max_participants = request.form.get('max_participants')
        start_time_str = request.form.get('start_time')
        end_time_str = request.form.get('end_time')
        registration_deadline_str = request.form.get('registration_deadline')
        
        credit_type_id = request.form.get('credit_type_id')
        base_credits = request.form.get('base_credits', '0')
        credit_per_hour = request.form.get('credit_per_hour', '0')
        min_credits = request.form.get('min_credits', '0')
        max_credits = request.form.get('max_credits')
        requires_check_in_out = request.form.get('requires_check_in_out', 'true') == 'true'
        
        valid, msg = validate_event_title(title)
        if not valid:
            flash(msg, 'danger')
            return redirect(url_for('events.create', club_id=club_id))
        
        valid, msg = validate_event_location(location)
        if not valid:
            flash(msg, 'danger')
            return redirect(url_for('events.create', club_id=club_id))
        
        valid, msg = validate_event_description(description)
        if not valid:
            flash(msg, 'danger')
            return redirect(url_for('events.create', club_id=club_id))
        
        valid, msg = validate_max_participants(max_participants)
        if not valid:
            flash(msg, 'danger')
            return redirect(url_for('events.create', club_id=club_id))
        
        description = sanitize_text(description)
        location = sanitize_text(location)
        
        try:
            start_time = datetime.strptime(start_time_str, '%Y-%m-%dT%H:%M') if start_time_str else None
            end_time = datetime.strptime(end_time_str, '%Y-%m-%dT%H:%M') if end_time_str else None
            registration_deadline = datetime.strptime(registration_deadline_str, '%Y-%m-%dT%H:%M') if registration_deadline_str else None
        except ValueError:
            flash('日期时间格式错误。', 'danger')
            return redirect(url_for('events.create', club_id=club_id))
        
        event = Event(
            title=title,
            description=description if description else None,
            location=location if location else None,
            club_id=club_id,
            organizer_id=current_user.id,
            max_participants=int(max_participants) if max_participants and max_participants.strip() else None,
            start_time=start_time,
            end_time=end_time,
            registration_deadline=registration_deadline,
            credit_type_id=int(credit_type_id) if credit_type_id else None,
            base_credits=float(base_credits) if base_credits else 0,
            credit_per_hour=float(credit_per_hour) if credit_per_hour else 0,
            min_credits=float(min_credits) if min_credits else 0,
            max_credits=float(max_credits) if max_credits else None,
            requires_check_in_out=requires_check_in_out
        )
        
        db.session.add(event)
        db.session.commit()
        
        flash('活动创建成功！', 'success')
        return redirect(url_for('events.detail', club_id=club_id, event_id=event.id))
    
    return render_template('events/create.html', club=club, credit_types=credit_types)

@events.route('/<int:club_id>/<int:event_id>')
def detail(club_id, event_id):
    club = Club.query.get_or_404(club_id)
    event = Event.query.get_or_404(event_id)
    
    if event.club_id != club_id:
        abort(404)
    
    registrations = EventRegistration.query.filter_by(event_id=event_id).join(User).all()
    
    user_role = None
    user_registration = None
    if current_user.is_authenticated:
        user_role = current_user.get_role_in_club(club_id)
        user_registration = EventRegistration.query.filter_by(
            event_id=event_id, user_id=current_user.id
        ).first()
    
    return render_template('events/detail.html', club=club, event=event,
                          registrations=registrations, user_role=user_role,
                          user_registration=user_registration)

@events.route('/<int:club_id>/<int:event_id>/register', methods=['POST'])
@login_required
def register(club_id, event_id):
    club = Club.query.get_or_404(club_id)
    event = Event.query.get_or_404(event_id)
    
    if event.club_id != club_id:
        abort(404)
    
    membership = Membership.query.filter_by(
        user_id=current_user.id, club_id=club_id, status='approved'
    ).first()
    
    if not membership:
        flash('只有社团成员才能报名活动。', 'danger')
        return redirect(url_for('events.detail', club_id=club_id, event_id=event_id))
    
    if event.registration_deadline and datetime.utcnow() > event.registration_deadline:
        flash('报名时间已截止。', 'danger')
        return redirect(url_for('events.detail', club_id=club_id, event_id=event_id))
    
    if event.status not in ['planned', 'active']:
        flash('该活动已结束或取消，无法报名。', 'danger')
        return redirect(url_for('events.detail', club_id=club_id, event_id=event_id))
    
    existing_registration = EventRegistration.query.filter_by(
        event_id=event_id, user_id=current_user.id
    ).first()
    
    if existing_registration:
        flash('您已经报名过该活动了。', 'warning')
        return redirect(url_for('events.detail', club_id=club_id, event_id=event_id))
    
    if event.max_participants:
        current_registrations = EventRegistration.query.filter_by(event_id=event_id).count()
        if current_registrations >= event.max_participants:
            flash('报名人数已满。', 'danger')
            return redirect(url_for('events.detail', club_id=club_id, event_id=event_id))
    
    registration = EventRegistration(
        event_id=event_id,
        user_id=current_user.id
    )
    
    db.session.add(registration)
    db.session.commit()
    
    flash('报名成功！', 'success')
    return redirect(url_for('events.detail', club_id=club_id, event_id=event_id))

@events.route('/<int:club_id>/<int:event_id>/cancel', methods=['POST'])
@login_required
def cancel(club_id, event_id):
    club = Club.query.get_or_404(club_id)
    event = Event.query.get_or_404(event_id)
    
    if event.club_id != club_id:
        abort(404)
    
    registration = EventRegistration.query.filter_by(
        event_id=event_id, user_id=current_user.id
    ).first()
    
    if not registration:
        flash('您没有报名该活动。', 'warning')
        return redirect(url_for('events.detail', club_id=club_id, event_id=event_id))
    
    if registration.checked_in:
        flash('您已签到，无法取消报名。', 'danger')
        return redirect(url_for('events.detail', club_id=club_id, event_id=event_id))
    
    db.session.delete(registration)
    db.session.commit()
    
    flash('已取消报名。', 'info')
    return redirect(url_for('events.detail', club_id=club_id, event_id=event_id))

@events.route('/<int:club_id>/<int:event_id>/checkin/<int:reg_id>', methods=['POST'])
@login_required
def checkin(club_id, event_id, reg_id):
    club = Club.query.get_or_404(club_id)
    
    if not current_user.has_club_permission(club_id, 'manage_events'):
        abort(403)
    
    registration = EventRegistration.query.get_or_404(reg_id)
    
    if registration.event_id != event_id:
        abort(404)
    
    if registration.checked_in:
        flash('该成员已签到。', 'warning')
        return redirect(url_for('events.detail', club_id=club_id, event_id=event_id))
    
    registration.checked_in = True
    registration.checked_in_at = datetime.utcnow()
    
    db.session.commit()
    
    flash('签到成功。', 'success')
    return redirect(url_for('events.detail', club_id=club_id, event_id=event_id))

@events.route('/<int:club_id>/<int:event_id>/checkout/<int:reg_id>', methods=['POST'])
@login_required
def checkout(club_id, event_id, reg_id):
    club = Club.query.get_or_404(club_id)
    
    if not current_user.has_club_permission(club_id, 'manage_events'):
        abort(403)
    
    registration = EventRegistration.query.get_or_404(reg_id)
    
    if registration.event_id != event_id:
        abort(404)
    
    if not registration.checked_in:
        flash('该成员尚未签到，无法签退。', 'warning')
        return redirect(url_for('events.detail', club_id=club_id, event_id=event_id))
    
    if registration.checked_out:
        flash('该成员已签退。', 'warning')
        return redirect(url_for('events.detail', club_id=club_id, event_id=event_id))
    
    registration.checked_out = True
    registration.checked_out_at = datetime.utcnow()
    
    if registration.checked_in_at and registration.checked_out_at:
        duration = registration.checked_out_at - registration.checked_in_at
        registration.actual_hours = round(duration.total_seconds() / 3600, 2)
    
    db.session.commit()
    
    flash('签退成功。', 'success')
    return redirect(url_for('events.detail', club_id=club_id, event_id=event_id))

@events.route('/<int:club_id>/<int:event_id>/update_status', methods=['POST'])
@login_required
def update_status(club_id, event_id):
    club = Club.query.get_or_404(club_id)
    event = Event.query.get_or_404(event_id)
    
    if not current_user.has_club_permission(club_id, 'manage_events'):
        abort(403)
    
    if event.club_id != club_id:
        abort(404)
    
    new_status = request.form.get('status')
    
    if new_status not in ['planned', 'active', 'completed', 'cancelled']:
        flash('无效的状态。', 'danger')
        return redirect(url_for('events.detail', club_id=club_id, event_id=event_id))
    
    event.status = new_status
    db.session.commit()
    
    flash('活动状态已更新。', 'success')
    return redirect(url_for('events.detail', club_id=club_id, event_id=event_id))

@events.route('/<int:club_id>/<int:event_id>/results', methods=['POST'])
@login_required
def submit_results(club_id, event_id):
    club = Club.query.get_or_404(club_id)
    event = Event.query.get_or_404(event_id)
    
    if not current_user.has_club_permission(club_id, 'manage_events'):
        abort(403)
    
    if event.club_id != club_id:
        abort(404)
    
    results = request.form.get('results', '').strip()
    
    valid, msg = validate_event_results(results)
    if not valid:
        flash(msg, 'danger')
        return redirect(url_for('events.detail', club_id=club_id, event_id=event_id))
    
    results = sanitize_text(results)
    
    event.results = results if results else None
    event.status = 'completed'
    
    db.session.commit()
    
    flash('活动成果已归档。', 'success')
    return redirect(url_for('events.detail', club_id=club_id, event_id=event_id))
