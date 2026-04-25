from flask import Blueprint, render_template, redirect, url_for, flash, request, abort
from flask_login import login_required, current_user
from datetime import datetime, timedelta
from sqlalchemy import func
from app import db
from app.models import Club, Expense, Budget
from app.security import (
    validate_expense_description, validate_expense_category, validate_amount,
    validate_budget_title, validate_budget_text, validate_budget_comments,
    sanitize_text
)

finances = Blueprint('finances', __name__)

@finances.route('/<int:club_id>')
@login_required
def dashboard(club_id):
    club = Club.query.get_or_404(club_id)
    
    if not current_user.has_club_permission(club_id, 'view_finances'):
        abort(403)
    
    total_income = db.session.query(func.sum(Expense.amount)).filter(
        Expense.club_id == club_id,
        Expense.type == 'income'
    ).scalar() or 0
    
    total_expense = db.session.query(func.sum(Expense.amount)).filter(
        Expense.club_id == club_id,
        Expense.type == 'expense'
    ).scalar() or 0
    
    balance = total_income - total_expense
    
    current_month = datetime.utcnow().replace(day=1)
    next_month = (current_month + timedelta(days=32)).replace(day=1)
    
    monthly_income = db.session.query(func.sum(Expense.amount)).filter(
        Expense.club_id == club_id,
        Expense.type == 'income',
        Expense.date >= current_month,
        Expense.date < next_month
    ).scalar() or 0
    
    monthly_expense = db.session.query(func.sum(Expense.amount)).filter(
        Expense.club_id == club_id,
        Expense.type == 'expense',
        Expense.date >= current_month,
        Expense.date < next_month
    ).scalar() or 0
    
    recent_expenses = Expense.query.filter_by(
        club_id=club_id
    ).order_by(Expense.date.desc()).limit(10).all()
    
    pending_budgets = Budget.query.filter_by(
        club_id=club_id, status='pending'
    ).order_by(Budget.submitted_at.desc()).all()
    
    user_role = current_user.get_role_in_club(club_id)
    
    return render_template('finances/dashboard.html', club=club,
                          total_income=total_income, total_expense=total_expense,
                          balance=balance, monthly_income=monthly_income,
                          monthly_expense=monthly_expense, recent_expenses=recent_expenses,
                          pending_budgets=pending_budgets, user_role=user_role)

@finances.route('/<int:club_id>/expenses')
@login_required
def expenses(club_id):
    club = Club.query.get_or_404(club_id)
    
    if not current_user.has_club_permission(club_id, 'view_finances'):
        abort(403)
    
    type_filter = request.args.get('type', '')
    category_filter = request.args.get('category', '')
    start_date = request.args.get('start_date', '')
    end_date = request.args.get('end_date', '')
    
    query = Expense.query.filter_by(club_id=club_id)
    
    if type_filter:
        query = query.filter_by(type=type_filter)
    
    if category_filter:
        query = query.filter_by(category=category_filter)
    
    if start_date:
        try:
            start = datetime.strptime(start_date, '%Y-%m-%d')
            query = query.filter(Expense.date >= start)
        except ValueError:
            pass
    
    if end_date:
        try:
            end = datetime.strptime(end_date, '%Y-%m-%d') + timedelta(days=1)
            query = query.filter(Expense.date < end)
        except ValueError:
            pass
    
    expenses = query.order_by(Expense.date.desc()).all()
    
    categories = db.session.query(Expense.category).filter(
        Expense.club_id == club_id
    ).distinct().all()
    categories = [c[0] for c in categories if c[0]]
    
    user_role = current_user.get_role_in_club(club_id)
    
    return render_template('finances/expenses.html', club=club, expenses=expenses,
                          type_filter=type_filter, category_filter=category_filter,
                          categories=categories, start_date=start_date, end_date=end_date,
                          user_role=user_role)

@finances.route('/<int:club_id>/expenses/create', methods=['GET', 'POST'])
@login_required
def create_expense(club_id):
    club = Club.query.get_or_404(club_id)
    
    if not current_user.has_club_permission(club_id, 'manage_finances'):
        abort(403)
    
    if request.method == 'POST':
        expense_type = request.form.get('type')
        amount = request.form.get('amount')
        description = request.form.get('description', '').strip()
        category = request.form.get('category', '').strip()
        date_str = request.form.get('date')
        
        valid, msg = validate_amount(amount)
        if not valid:
            flash(msg, 'danger')
            return redirect(url_for('finances.create_expense', club_id=club_id))
        
        valid, msg = validate_expense_description(description)
        if not valid:
            flash(msg, 'danger')
            return redirect(url_for('finances.create_expense', club_id=club_id))
        
        valid, msg = validate_expense_category(category)
        if not valid:
            flash(msg, 'danger')
            return redirect(url_for('finances.create_expense', club_id=club_id))
        
        amount = float(amount)
        description = sanitize_text(description)
        category = sanitize_text(category)
        
        try:
            expense_date = datetime.strptime(date_str, '%Y-%m-%d') if date_str else datetime.utcnow()
        except ValueError:
            flash('日期格式错误。', 'danger')
            return redirect(url_for('finances.create_expense', club_id=club_id))
        
        if expense_type not in ['income', 'expense']:
            flash('请选择有效的收支类型。', 'danger')
            return redirect(url_for('finances.create_expense', club_id=club_id))
        
        expense = Expense(
            club_id=club_id,
            type=expense_type,
            amount=amount,
            description=description if description else None,
            category=category if category else None,
            date=expense_date,
            recorded_by=current_user.id
        )
        
        db.session.add(expense)
        db.session.commit()
        
        flash('记录添加成功！', 'success')
        return redirect(url_for('finances.expenses', club_id=club_id))
    
    user_role = current_user.get_role_in_club(club_id)
    return render_template('finances/create_expense.html', club=club, user_role=user_role)

@finances.route('/<int:club_id>/budgets')
@login_required
def budgets(club_id):
    club = Club.query.get_or_404(club_id)
    
    if not current_user.has_club_permission(club_id, 'view_finances'):
        abort(403)
    
    status_filter = request.args.get('status', '')
    
    query = Budget.query.filter_by(club_id=club_id)
    
    if status_filter:
        query = query.filter_by(status=status_filter)
    
    budgets = query.order_by(Budget.submitted_at.desc()).all()
    
    user_role = current_user.get_role_in_club(club_id)
    
    return render_template('finances/budgets.html', club=club, budgets=budgets,
                          status_filter=status_filter, user_role=user_role)

@finances.route('/<int:club_id>/budgets/create', methods=['GET', 'POST'])
@login_required
def create_budget(club_id):
    club = Club.query.get_or_404(club_id)
    
    if not current_user.has_club_permission(club_id, 'manage_finances'):
        abort(403)
    
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        description = request.form.get('description', '').strip()
        total_amount = request.form.get('total_amount')
        items = request.form.get('items', '').strip()
        
        valid, msg = validate_budget_title(title)
        if not valid:
            flash(msg, 'danger')
            return redirect(url_for('finances.create_budget', club_id=club_id))
        
        valid, msg = validate_budget_text(description)
        if not valid:
            flash(msg, 'danger')
            return redirect(url_for('finances.create_budget', club_id=club_id))
        
        valid, msg = validate_amount(total_amount)
        if not valid:
            flash(msg, 'danger')
            return redirect(url_for('finances.create_budget', club_id=club_id))
        
        valid, msg = validate_budget_text(items)
        if not valid:
            flash(msg, 'danger')
            return redirect(url_for('finances.create_budget', club_id=club_id))
        
        total_amount = float(total_amount)
        description = sanitize_text(description)
        items = sanitize_text(items)
        
        budget = Budget(
            club_id=club_id,
            title=title,
            description=description if description else None,
            total_amount=total_amount,
            items=items if items else None,
            submitted_by_id=current_user.id
        )
        
        db.session.add(budget)
        db.session.commit()
        
        flash('预算申请已提交！', 'success')
        return redirect(url_for('finances.budgets', club_id=club_id))
    
    user_role = current_user.get_role_in_club(club_id)
    return render_template('finances/create_budget.html', club=club, user_role=user_role)

@finances.route('/<int:club_id>/budgets/<int:budget_id>/approve', methods=['POST'])
@login_required
def approve_budget(club_id, budget_id):
    club = Club.query.get_or_404(club_id)
    
    if not current_user.is_club_president(club_id):
        abort(403)
    
    budget = Budget.query.get_or_404(budget_id)
    
    if budget.club_id != club_id or budget.status != 'pending':
        abort(400)
    
    comments = request.form.get('comments', '').strip()
    
    valid, msg = validate_budget_comments(comments)
    if not valid:
        flash(msg, 'danger')
        return redirect(url_for('finances.budgets', club_id=club_id))
    
    comments = sanitize_text(comments)
    
    budget.status = 'approved'
    budget.approver_id = current_user.id
    budget.approved_at = datetime.utcnow()
    budget.comments = comments if comments else None
    
    db.session.commit()
    
    flash('预算已批准。', 'success')
    return redirect(url_for('finances.budgets', club_id=club_id))

@finances.route('/<int:club_id>/budgets/<int:budget_id>/reject', methods=['POST'])
@login_required
def reject_budget(club_id, budget_id):
    club = Club.query.get_or_404(club_id)
    
    if not current_user.is_club_president(club_id):
        abort(403)
    
    budget = Budget.query.get_or_404(budget_id)
    
    if budget.club_id != club_id or budget.status != 'pending':
        abort(400)
    
    comments = request.form.get('comments', '').strip()
    
    valid, msg = validate_budget_comments(comments)
    if not valid:
        flash(msg, 'danger')
        return redirect(url_for('finances.budgets', club_id=club_id))
    
    comments = sanitize_text(comments)
    
    budget.status = 'rejected'
    budget.approver_id = current_user.id
    budget.approved_at = datetime.utcnow()
    budget.comments = comments if comments else None
    
    db.session.commit()
    
    flash('预算已拒绝。', 'info')
    return redirect(url_for('finances.budgets', club_id=club_id))

@finances.route('/<int:club_id>/reports')
@login_required
def reports(club_id):
    club = Club.query.get_or_404(club_id)
    
    if not current_user.has_club_permission(club_id, 'view_finances'):
        abort(403)
    
    report_type = request.args.get('type', 'monthly')
    year = request.args.get('year', str(datetime.utcnow().year))
    month = request.args.get('month', str(datetime.utcnow().month))
    
    try:
        year = int(year)
        month = int(month)
    except ValueError:
        year = datetime.utcnow().year
        month = datetime.utcnow().month
    
    income_data = []
    expense_data = []
    category_breakdown = {}
    
    if report_type == 'monthly':
        start_date = datetime(year, month, 1)
        if month == 12:
            end_date = datetime(year + 1, 1, 1)
        else:
            end_date = datetime(year, month + 1, 1)
        
        daily_income = db.session.query(
            func.date(Expense.date).label('date'),
            func.sum(Expense.amount).label('total')
        ).filter(
            Expense.club_id == club_id,
            Expense.type == 'income',
            Expense.date >= start_date,
            Expense.date < end_date
        ).group_by(func.date(Expense.date)).all()
        
        daily_expense = db.session.query(
            func.date(Expense.date).label('date'),
            func.sum(Expense.amount).label('total')
        ).filter(
            Expense.club_id == club_id,
            Expense.type == 'expense',
            Expense.date >= start_date,
            Expense.date < end_date
        ).group_by(func.date(Expense.date)).all()
        
        income_data = {str(row.date): row.total for row in daily_income}
        expense_data = {str(row.date): row.total for row in daily_expense}
        
        category_breakdown = db.session.query(
            Expense.category,
            Expense.type,
            func.sum(Expense.amount).label('total')
        ).filter(
            Expense.club_id == club_id,
            Expense.date >= start_date,
            Expense.date < end_date
        ).group_by(Expense.category, Expense.type).all()
    
    elif report_type == 'yearly':
        start_date = datetime(year, 1, 1)
        end_date = datetime(year + 1, 1, 1)
        
        monthly_income = db.session.query(
            func.strftime('%m', Expense.date).label('month'),
            func.sum(Expense.amount).label('total')
        ).filter(
            Expense.club_id == club_id,
            Expense.type == 'income',
            Expense.date >= start_date,
            Expense.date < end_date
        ).group_by(func.strftime('%m', Expense.date)).all()
        
        monthly_expense = db.session.query(
            func.strftime('%m', Expense.date).label('month'),
            func.sum(Expense.amount).label('total')
        ).filter(
            Expense.club_id == club_id,
            Expense.type == 'expense',
            Expense.date >= start_date,
            Expense.date < end_date
        ).group_by(func.strftime('%m', Expense.date)).all()
        
        income_data = {row.month: row.total for row in monthly_income}
        expense_data = {row.month: row.total for row in monthly_expense}
        
        category_breakdown = db.session.query(
            Expense.category,
            Expense.type,
            func.sum(Expense.amount).label('total')
        ).filter(
            Expense.club_id == club_id,
            Expense.date >= start_date,
            Expense.date < end_date
        ).group_by(Expense.category, Expense.type).all()
    
    total_income = db.session.query(func.sum(Expense.amount)).filter(
        Expense.club_id == club_id,
        Expense.type == 'income'
    ).scalar() or 0
    
    total_expense = db.session.query(func.sum(Expense.amount)).filter(
        Expense.club_id == club_id,
        Expense.type == 'expense'
    ).scalar() or 0
    
    user_role = current_user.get_role_in_club(club_id)
    
    return render_template('finances/reports.html', club=club,
                          report_type=report_type, year=year, month=month,
                          income_data=income_data, expense_data=expense_data,
                          category_breakdown=category_breakdown,
                          total_income=total_income, total_expense=total_expense,
                          user_role=user_role)
