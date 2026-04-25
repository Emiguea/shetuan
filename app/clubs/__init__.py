from flask import Blueprint, render_template, redirect, url_for, flash, request, abort
from flask_login import login_required, current_user
from datetime import datetime
from app import db
from app.models import Club, Membership, Announcement, Recruitment
from app.security import (
    validate_club_name, validate_club_category, validate_club_description,
    validate_announcement_title, validate_announcement_content,
    validate_recruitment_title, validate_recruitment_text,
    sanitize_text
)

clubs = Blueprint('clubs', __name__)

@clubs.route('/')
def list():
    search = request.args.get('search', '')
    category = request.args.get('category', '')
    
    query = Club.query.filter_by(status='active')
    
    if search:
        query = query.filter(
            db.or_(
                Club.name.contains(search),
                Club.description.contains(search)
            )
        )
    
    if category:
        query = query.filter_by(category=category)
    
    clubs = query.all()
    
    categories = db.session.query(Club.category).distinct().all()
    categories = [c[0] for c in categories if c[0]]
    
    return render_template('clubs/list.html', clubs=clubs, search=search, 
                          category=category, categories=categories)

@clubs.route('/create', methods=['GET', 'POST'])
@login_required
def create():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        description = request.form.get('description', '').strip()
        category = request.form.get('category', '').strip()
        
        valid, msg = validate_club_name(name)
        if not valid:
            flash(msg, 'danger')
            return redirect(url_for('clubs.create'))
        
        valid, msg = validate_club_category(category)
        if not valid:
            flash(msg, 'danger')
            return redirect(url_for('clubs.create'))
        
        valid, msg = validate_club_description(description)
        if not valid:
            flash(msg, 'danger')
            return redirect(url_for('clubs.create'))
        
        description = sanitize_text(description)
        
        existing_club = Club.query.filter_by(name=name).first()
        if existing_club:
            flash('该社团名称已存在！', 'danger')
            return redirect(url_for('clubs.create'))
        
        new_club = Club(
            name=name,
            description=description if description else None,
            category=category if category else None,
            president_id=current_user.id
        )
        
        db.session.add(new_club)
        db.session.flush()
        
        membership = Membership(
            user_id=current_user.id,
            club_id=new_club.id,
            role='president',
            status='approved',
            approved_at=datetime.utcnow(),
            approved_by=current_user.id
        )
        db.session.add(membership)
        db.session.commit()
        
        flash('社团创建成功！', 'success')
        return redirect(url_for('clubs.detail', club_id=new_club.id))
    
    return render_template('clubs/create.html')

@clubs.route('/<int:club_id>')
def detail(club_id):
    club = Club.query.get_or_404(club_id)
    
    recent_announcements = Announcement.query.filter_by(
        club_id=club_id, status='published'
    ).order_by(Announcement.created_at.desc()).limit(5).all()
    
    active_recruitments = Recruitment.query.filter_by(
        club_id=club_id, status='active'
    ).order_by(Recruitment.created_at.desc()).all()
    
    member_count = club.get_member_count()
    
    user_role = None
    if current_user.is_authenticated:
        user_role = current_user.get_role_in_club(club_id)
    
    return render_template('clubs/detail.html', club=club, 
                          recent_announcements=recent_announcements,
                          active_recruitments=active_recruitments,
                          member_count=member_count,
                          user_role=user_role)

@clubs.route('/<int:club_id>/announcements')
def announcements(club_id):
    club = Club.query.get_or_404(club_id)
    
    announcements = Announcement.query.filter_by(
        club_id=club_id, status='published'
    ).order_by(Announcement.is_pinned.desc(), Announcement.created_at.desc()).all()
    
    user_role = None
    if current_user.is_authenticated:
        user_role = current_user.get_role_in_club(club_id)
    
    return render_template('clubs/announcements.html', club=club,
                          announcements=announcements, user_role=user_role)

@clubs.route('/<int:club_id>/announcements/create', methods=['GET', 'POST'])
@login_required
def create_announcement(club_id):
    club = Club.query.get_or_404(club_id)
    
    if not current_user.has_club_permission(club_id, 'manage_announcements'):
        abort(403)
    
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        content = request.form.get('content', '').strip()
        is_pinned = request.form.get('is_pinned') == 'on'
        
        valid, msg = validate_announcement_title(title)
        if not valid:
            flash(msg, 'danger')
            return redirect(url_for('clubs.create_announcement', club_id=club_id))
        
        valid, msg = validate_announcement_content(content)
        if not valid:
            flash(msg, 'danger')
            return redirect(url_for('clubs.create_announcement', club_id=club_id))
        
        content = sanitize_text(content)
        
        announcement = Announcement(
            title=title,
            content=content,
            club_id=club_id,
            author_id=current_user.id,
            is_pinned=is_pinned
        )
        
        db.session.add(announcement)
        db.session.commit()
        
        flash('公告发布成功！', 'success')
        return redirect(url_for('clubs.announcements', club_id=club_id))
    
    return render_template('clubs/create_announcement.html', club=club)

@clubs.route('/<int:club_id>/recruitments')
def recruitments(club_id):
    club = Club.query.get_or_404(club_id)
    
    recruitments = Recruitment.query.filter_by(
        club_id=club_id
    ).order_by(Recruitment.created_at.desc()).all()
    
    user_role = None
    if current_user.is_authenticated:
        user_role = current_user.get_role_in_club(club_id)
    
    return render_template('clubs/recruitments.html', club=club,
                          recruitments=recruitments, user_role=user_role)

@clubs.route('/<int:club_id>/recruitments/create', methods=['GET', 'POST'])
@login_required
def create_recruitment(club_id):
    club = Club.query.get_or_404(club_id)
    
    if not current_user.has_club_permission(club_id, 'manage_recruitments'):
        abort(403)
    
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        description = request.form.get('description', '').strip()
        requirements = request.form.get('requirements', '').strip()
        positions = request.form.get('positions', '').strip()
        
        start_date_str = request.form.get('start_date')
        end_date_str = request.form.get('end_date')
        
        valid, msg = validate_recruitment_title(title)
        if not valid:
            flash(msg, 'danger')
            return redirect(url_for('clubs.create_recruitment', club_id=club_id))
        
        valid, msg = validate_recruitment_text(description)
        if not valid:
            flash(msg, 'danger')
            return redirect(url_for('clubs.create_recruitment', club_id=club_id))
        
        valid, msg = validate_recruitment_text(requirements)
        if not valid:
            flash(msg, 'danger')
            return redirect(url_for('clubs.create_recruitment', club_id=club_id))
        
        valid, msg = validate_recruitment_text(positions)
        if not valid:
            flash(msg, 'danger')
            return redirect(url_for('clubs.create_recruitment', club_id=club_id))
        
        description = sanitize_text(description)
        requirements = sanitize_text(requirements)
        positions = sanitize_text(positions)
        
        start_date = datetime.strptime(start_date_str, '%Y-%m-%d') if start_date_str else datetime.utcnow()
        end_date = datetime.strptime(end_date_str, '%Y-%m-%d') if end_date_str else None
        
        recruitment = Recruitment(
            title=title,
            description=description if description else None,
            requirements=requirements if requirements else None,
            positions=positions if positions else None,
            club_id=club_id,
            author_id=current_user.id,
            start_date=start_date,
            end_date=end_date
        )
        
        db.session.add(recruitment)
        db.session.commit()
        
        flash('招新信息发布成功！', 'success')
        return redirect(url_for('clubs.recruitments', club_id=club_id))
    
    return render_template('clubs/create_recruitment.html', club=club)
