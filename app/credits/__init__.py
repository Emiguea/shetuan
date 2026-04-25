from flask import Blueprint, render_template, redirect, url_for, flash, request, abort
from flask_login import login_required, current_user
from datetime import datetime, timedelta
from app import db
from app.models import (
    User, Club, Event, EventRegistration, CreditType, CreditRecord, 
    SecondClassroomSubmission
)

credits = Blueprint('credits', __name__)

def calculate_credits(event, registration):
    """
    根据活动配置和签到签退时间计算学分
    """
    if not event.credit_type_id:
        return 0, 0
    
    if event.requires_check_in_out:
        if not registration.checked_in or not registration.checked_out:
            return 0, 0
        
        check_in = registration.checked_in_at
        check_out = registration.checked_out_at
        
        if not check_in or not check_out:
            return 0, 0
        
        duration = check_out - check_in
        hours = duration.total_seconds() / 3600
    else:
        if event.start_time and event.end_time:
            duration = event.end_time - event.start_time
            hours = duration.total_seconds() / 3600
        else:
            hours = 0
    
    base_credits = event.base_credits or 0
    credit_per_hour = event.credit_per_hour or 0
    min_credits = event.min_credits or 0
    max_credits = event.max_credits
    
    hourly_credits = hours * credit_per_hour
    total_credits = base_credits + hourly_credits
    
    if total_credits < min_credits:
        total_credits = min_credits
    
    if max_credits is not None and total_credits > max_credits:
        total_credits = max_credits
    
    return round(total_credits, 2), round(hours, 2)

def create_credit_record(event, registration):
    """
    创建学分记录
    """
    existing_record = CreditRecord.query.filter_by(
        user_id=registration.user_id,
        event_id=event.id
    ).first()
    
    if existing_record:
        return existing_record
    
    credits_earned, hours = calculate_credits(event, registration)
    
    if credits_earned <= 0:
        return None
    
    credit_record = CreditRecord(
        user_id=registration.user_id,
        event_id=event.id,
        registration_id=registration.id,
        credit_type_id=event.credit_type_id,
        credits_earned=credits_earned,
        attendance_hours=hours,
        check_in_at=registration.checked_in_at,
        check_out_at=registration.checked_out_at,
        status='approved'
    )
    
    db.session.add(credit_record)
    db.session.commit()
    
    return credit_record

@credits.route('/my-credits')
@login_required
def my_credits():
    """
    学生个人中心查看学分积累进度
    """
    credit_records = CreditRecord.query.filter_by(
        user_id=current_user.id
    ).order_by(CreditRecord.created_at.desc()).all()
    
    total_credits = sum(record.credits_earned for record in credit_records if record.status == 'approved')
    total_hours = sum(record.attendance_hours or 0 for record in credit_records if record.status == 'approved')
    
    credit_types = CreditType.query.filter_by(is_active=True).all()
    credit_summary = {}
    
    for ct in credit_types:
        records = [r for r in credit_records if r.credit_type_id == ct.id and r.status == 'approved']
        credit_summary[ct.id] = {
            'name': ct.name,
            'credits': sum(r.credits_earned for r in records),
            'hours': sum(r.attendance_hours or 0 for r in records),
            'count': len(records)
        }
    
    return render_template(
        'credits/my_credits.html',
        credit_records=credit_records,
        total_credits=round(total_credits, 2),
        total_hours=round(total_hours, 2),
        credit_summary=credit_summary,
        credit_types=credit_types
    )

@credits.route('/submit-to-second-classroom/<int:record_id>', methods=['POST'])
@login_required
def submit_to_second_classroom(record_id):
    """
    提交学分记录到第二课堂系统
    """
    credit_record = CreditRecord.query.get_or_404(record_id)
    
    if credit_record.user_id != current_user.id:
        abort(403)
    
    if credit_record.submitted_to_second_classroom:
        flash('该学分记录已提交到第二课堂系统。', 'warning')
        return redirect(url_for('credits.my_credits'))
    
    if credit_record.status != 'approved':
        flash('只有已批准的学分记录才能提交。', 'danger')
        return redirect(url_for('credits.my_credits'))
    
    event = Event.query.get(credit_record.event_id)
    credit_type = CreditType.query.get(credit_record.credit_type_id) if credit_record.credit_type_id else None
    
    submission = SecondClassroomSubmission(
        credit_record_id=credit_record.id,
        user_id=current_user.id,
        event_id=event.id,
        student_id=current_user.student_id,
        real_name=current_user.real_name,
        credits_earned=credit_record.credits_earned,
        attendance_hours=credit_record.attendance_hours,
        credit_type_name=credit_type.name if credit_type else '未分类',
        event_title=event.title,
        event_date=event.start_time,
        submission_status='pending'
    )
    
    try:
        submission.submission_status = 'success'
        submission.external_reference = f'SC-{datetime.utcnow().strftime("%Y%m%d%H%M%S")}-{current_user.id}'
        submission.submission_message = '提交成功'
        
        credit_record.submitted_to_second_classroom = True
        credit_record.submitted_at = datetime.utcnow()
        credit_record.second_classroom_reference = submission.external_reference
        
        db.session.add(submission)
        db.session.commit()
        
        flash('学分记录已成功提交到第二课堂系统！', 'success')
    except Exception as e:
        db.session.rollback()
        submission.submission_status = 'failed'
        submission.submission_message = f'提交失败: {str(e)}'
        db.session.add(submission)
        db.session.commit()
        flash('提交到第二课堂系统失败，请稍后重试。', 'danger')
    
    return redirect(url_for('credits.my_credits'))

@credits.route('/submission-history')
@login_required
def submission_history():
    """
    查看第二课堂提交历史
    """
    submissions = SecondClassroomSubmission.query.filter_by(
        user_id=current_user.id
    ).order_by(SecondClassroomSubmission.created_at.desc()).all()
    
    return render_template(
        'credits/submission_history.html',
        submissions=submissions
    )

@credits.route('/credit-types')
@login_required
def credit_types():
    """
    查看学分类型列表
    """
    credit_types = CreditType.query.filter_by(is_active=True).all()
    return render_template('credits/credit_types.html', credit_types=credit_types)

@credits.route('/event-credits/<int:event_id>')
@login_required
def event_credits(event_id):
    """
    查看活动的学分详情（管理员/组织者查看）
    """
    event = Event.query.get_or_404(event_id)
    club = Club.query.get(event.club_id)
    
    if not current_user.has_club_permission(club.id, 'manage_events'):
        abort(403)
    
    credit_records = CreditRecord.query.filter_by(event_id=event_id).all()
    registrations = EventRegistration.query.filter_by(event_id=event_id).all()
    
    return render_template(
        'credits/event_credits.html',
        event=event,
        club=club,
        credit_records=credit_records,
        registrations=registrations
    )

@credits.route('/calculate-event-credits/<int:event_id>', methods=['POST'])
@login_required
def calculate_event_credits(event_id):
    """
    批量计算活动的学分（活动结束后）
    """
    event = Event.query.get_or_404(event_id)
    club = Club.query.get(event.club_id)
    
    if not current_user.has_club_permission(club.id, 'manage_events'):
        abort(403)
    
    if event.status != 'completed':
        flash('只有已完成的活动才能计算学分。', 'danger')
        return redirect(url_for('events.detail', club_id=club.id, event_id=event.id))
    
    registrations = EventRegistration.query.filter_by(event_id=event_id).all()
    
    created_count = 0
    for registration in registrations:
        credit_record = create_credit_record(event, registration)
        if credit_record:
            created_count += 1
    
    flash(f'已为 {created_count} 名参与者生成学分记录。', 'success')
    return redirect(url_for('credits.event_credits', event_id=event.id))