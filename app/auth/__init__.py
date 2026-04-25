from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user
from app import db
from app.models import User
from app.security import (
    validate_username, validate_email, validate_real_name,
    validate_student_id, validate_phone, sanitize_text
)

auth = Blueprint('auth', __name__)

@auth.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))
    
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        real_name = request.form.get('real_name', '').strip()
        student_id = request.form.get('student_id', '').strip()
        phone = request.form.get('phone', '').strip()
        
        if password != confirm_password:
            flash('两次输入的密码不一致！', 'danger')
            return redirect(url_for('auth.register'))
        
        valid, msg = validate_username(username)
        if not valid:
            flash(msg, 'danger')
            return redirect(url_for('auth.register'))
        
        valid, msg = validate_email(email)
        if not valid:
            flash(msg, 'danger')
            return redirect(url_for('auth.register'))
        
        valid, msg = validate_real_name(real_name)
        if not valid:
            flash(msg, 'danger')
            return redirect(url_for('auth.register'))
        
        valid, msg = validate_student_id(student_id)
        if not valid:
            flash(msg, 'danger')
            return redirect(url_for('auth.register'))
        
        valid, msg = validate_phone(phone)
        if not valid:
            flash(msg, 'danger')
            return redirect(url_for('auth.register'))
        
        user = User.query.filter_by(username=username).first()
        if user:
            flash('用户名已存在！', 'danger')
            return redirect(url_for('auth.register'))
        
        user = User.query.filter_by(email=email).first()
        if user:
            flash('邮箱已被注册！', 'danger')
            return redirect(url_for('auth.register'))
        
        new_user = User(
            username=username,
            email=email,
            real_name=real_name if real_name else None,
            student_id=student_id if student_id else None,
            phone=phone if phone else None
        )
        new_user.set_password(password)
        
        db.session.add(new_user)
        db.session.commit()
        
        flash('注册成功！请登录。', 'success')
        return redirect(url_for('auth.login'))
    
    return render_template('auth/register.html')

@auth.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        remember = request.form.get('remember', False)
        
        user = User.query.filter_by(username=username).first()
        
        if user and user.check_password(password):
            login_user(user, remember=remember)
            next_page = request.args.get('next')
            return redirect(next_page or url_for('main.index'))
        else:
            flash('登录失败！请检查用户名和密码。', 'danger')
    
    return render_template('auth/login.html')

@auth.route('/logout')
@login_required
def logout():
    logout_user()
    flash('您已成功退出登录。', 'info')
    return redirect(url_for('main.index'))

@auth.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    if request.method == 'POST':
        email = request.form.get('email', current_user.email).strip()
        real_name = request.form.get('real_name', current_user.real_name or '').strip()
        student_id = request.form.get('student_id', current_user.student_id or '').strip()
        phone = request.form.get('phone', current_user.phone or '').strip()
        
        valid, msg = validate_email(email)
        if not valid:
            flash(msg, 'danger')
            return redirect(url_for('auth.profile'))
        
        valid, msg = validate_real_name(real_name)
        if not valid:
            flash(msg, 'danger')
            return redirect(url_for('auth.profile'))
        
        valid, msg = validate_student_id(student_id)
        if not valid:
            flash(msg, 'danger')
            return redirect(url_for('auth.profile'))
        
        valid, msg = validate_phone(phone)
        if not valid:
            flash(msg, 'danger')
            return redirect(url_for('auth.profile'))
        
        existing_user = User.query.filter_by(email=email).first()
        if existing_user and existing_user.id != current_user.id:
            flash('该邮箱已被其他用户使用！', 'danger')
            return redirect(url_for('auth.profile'))
        
        current_user.email = email
        current_user.real_name = real_name if real_name else None
        current_user.student_id = student_id if student_id else None
        current_user.phone = phone if phone else None
        
        new_password = request.form.get('new_password')
        if new_password:
            confirm_password = request.form.get('confirm_password')
            if new_password == confirm_password:
                current_user.set_password(new_password)
                flash('密码已更新！', 'success')
            else:
                flash('两次输入的新密码不一致！', 'danger')
                return redirect(url_for('auth.profile'))
        
        db.session.commit()
        flash('个人信息已更新！', 'success')
        return redirect(url_for('auth.profile'))
    
    return render_template('auth/profile.html', user=current_user)
