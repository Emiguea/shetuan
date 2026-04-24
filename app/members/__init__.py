from flask import Blueprint, render_template, redirect, url_for, flash, request, abort
from flask_login import login_required, current_user
from datetime import datetime
from app import db
from app.models import Club, Membership, User

members = Blueprint('members', __name__)

@members.route('/<int:club_id>')
@login_required
def list(club_id):
    club = Club.query.get_or_404(club_id)
    
    if not current_user.has_club_permission(club_id, 'view_members'):
        abort(403)
    
    approved_members = Membership.query.filter_by(
        club_id=club_id, status='approved'
    ).join(User).order_by(Membership.joined_at).all()
    
    pending_requests = Membership.query.filter_by(
        club_id=club_id, status='pending'
    ).join(User).order_by(Membership.joined_at).all()
    
    user_role = current_user.get_role_in_club(club_id)
    
    return render_template('members/list.html', club=club,
                          approved_members=approved_members,
                          pending_requests=pending_requests,
                          user_role=user_role)

@members.route('/<int:club_id>/join', methods=['POST'])
@login_required
def join(club_id):
    club = Club.query.get_or_404(club_id)
    
    existing_membership = Membership.query.filter_by(
        user_id=current_user.id, club_id=club_id
    ).first()
    
    if existing_membership:
        if existing_membership.status == 'approved':
            flash('您已经是该社团的成员了！', 'warning')
        elif existing_membership.status == 'pending':
            flash('您的入会申请正在审核中，请耐心等待。', 'warning')
        return redirect(url_for('clubs.detail', club_id=club_id))
    
    membership = Membership(
        user_id=current_user.id,
        club_id=club_id,
        role='member',
        status='pending'
    )
    
    db.session.add(membership)
    db.session.commit()
    
    flash('入会申请已提交，请等待审核。', 'success')
    return redirect(url_for('clubs.detail', club_id=club_id))

@members.route('/<int:club_id>/leave', methods=['POST'])
@login_required
def leave(club_id):
    club = Club.query.get_or_404(club_id)
    
    membership = Membership.query.filter_by(
        user_id=current_user.id, club_id=club_id, status='approved'
    ).first()
    
    if not membership:
        flash('您不是该社团的成员。', 'warning')
        return redirect(url_for('clubs.detail', club_id=club_id))
    
    if membership.role == 'president':
        flash('社长不能退出社团，请先转让社长职位。', 'danger')
        return redirect(url_for('members.list', club_id=club_id))
    
    db.session.delete(membership)
    db.session.commit()
    
    flash('您已成功退出该社团。', 'info')
    return redirect(url_for('clubs.list'))

@members.route('/<int:club_id>/approve/<int:membership_id>', methods=['POST'])
@login_required
def approve(club_id, membership_id):
    club = Club.query.get_or_404(club_id)
    
    if not current_user.has_club_permission(club_id, 'manage_members'):
        abort(403)
    
    membership = Membership.query.get_or_404(membership_id)
    
    if membership.club_id != club_id or membership.status != 'pending':
        abort(400)
    
    membership.status = 'approved'
    membership.approved_at = datetime.utcnow()
    membership.approved_by = current_user.id
    
    db.session.commit()
    
    flash('已批准该用户的入会申请。', 'success')
    return redirect(url_for('members.list', club_id=club_id))

@members.route('/<int:club_id>/reject/<int:membership_id>', methods=['POST'])
@login_required
def reject(club_id, membership_id):
    club = Club.query.get_or_404(club_id)
    
    if not current_user.has_club_permission(club_id, 'manage_members'):
        abort(403)
    
    membership = Membership.query.get_or_404(membership_id)
    
    if membership.club_id != club_id or membership.status != 'pending':
        abort(400)
    
    db.session.delete(membership)
    db.session.commit()
    
    flash('已拒绝该用户的入会申请。', 'info')
    return redirect(url_for('members.list', club_id=club_id))

@members.route('/<int:club_id>/update_role/<int:membership_id>', methods=['POST'])
@login_required
def update_role(club_id, membership_id):
    club = Club.query.get_or_404(club_id)
    
    if not current_user.is_club_president(club_id):
        abort(403)
    
    membership = Membership.query.get_or_404(membership_id)
    
    if membership.club_id != club_id or membership.status != 'approved':
        abort(400)
    
    new_role = request.form.get('role')
    
    if new_role not in ['member', 'admin']:
        flash('无效的角色类型。', 'danger')
        return redirect(url_for('members.list', club_id=club_id))
    
    if membership.role == 'president':
        flash('不能修改社长的角色。', 'danger')
        return redirect(url_for('members.list', club_id=club_id))
    
    membership.role = new_role
    db.session.commit()
    
    flash('已更新成员角色。', 'success')
    return redirect(url_for('members.list', club_id=club_id))

@members.route('/<int:club_id>/remove/<int:membership_id>', methods=['POST'])
@login_required
def remove(club_id, membership_id):
    club = Club.query.get_or_404(club_id)
    
    if not current_user.has_club_permission(club_id, 'manage_members'):
        abort(403)
    
    membership = Membership.query.get_or_404(membership_id)
    
    if membership.club_id != club_id:
        abort(400)
    
    if membership.role == 'president':
        flash('不能移除社长。', 'danger')
        return redirect(url_for('members.list', club_id=club_id))
    
    if membership.user_id == current_user.id:
        flash('不能移除自己。', 'danger')
        return redirect(url_for('members.list', club_id=club_id))
    
    db.session.delete(membership)
    db.session.commit()
    
    flash('已从社团中移除该成员。', 'info')
    return redirect(url_for('members.list', club_id=club_id))
