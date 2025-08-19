from flask import Flask, render_template, redirect, url_for, flash, session, request
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from models import db, User, Expense
from forms import RegistrationForm, LoginForm, ExpenseForm, LimitForm
from datetime import datetime

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///budget.db'

db.init_app(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

@app.before_request
def create_tables_once():
    if not hasattr(app, 'tables_created'):
        db.create_all()
        app.tables_created = True

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


@app.route('/')
def home():
    return redirect(url_for('dashboard'))

@app.route('/register', methods=['GET', 'POST'])
def register():
    form = RegistrationForm()
    if form.validate_on_submit():
        if User.query.filter_by(username=form.username.data).first():
            flash('Username already taken.', 'danger')
            return redirect(url_for('register'))
        user = User(username=form.username.data)
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.commit()
        login_user(user)
        flash('Registration successful.', 'success')
        return redirect(url_for('dashboard'))
    return render_template('register.html', form=form)

@app.route('/login', methods=['GET', 'POST'])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        if user and user.check_password(form.password.data):
            login_user(user)
            flash('Logged in successfully.', 'success')
            return redirect(url_for('dashboard'))
        flash('Invalid credentials.', 'danger')
    return render_template('login.html', form=form)

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Logged out.', 'info')
    return redirect(url_for('login'))

@app.route('/dashboard', methods=['GET', 'POST'])
@login_required
def dashboard():
    form = ExpenseForm()
    if form.validate_on_submit():
        expense = Expense(
            amount=form.amount.data,
            category=form.category.data,
            user_id=current_user.id
        )
        db.session.add(expense)
        db.session.commit()
        flash('Expense added!', 'success')

        # Check spending limit
        if 'monthly_limit' in session:
            total = get_monthly_total(current_user.id)
            if total > session['monthly_limit']:
                flash('Warning: You have exceeded your monthly spending limit!', 'warning')

        return redirect(url_for('dashboard'))

    return render_template('dashboard.html', form=form)

@app.route('/set-limit', methods=['GET', 'POST'])
@login_required
def set_limit():
    form = LimitForm()
    if form.validate_on_submit():
        session['monthly_limit'] = form.limit.data
        flash(f'Monthly limit set to ${form.limit.data}', 'info')
        return redirect(url_for('dashboard'))
    return render_template('set_limit.html', form=form)

@app.route('/summary')
@login_required
def summary():
    expenses = Expense.query.filter_by(user_id=current_user.id).all()
    total = sum(exp.amount for exp in expenses)
    categories = {}
    for exp in expenses:
        categories[exp.category] = categories.get(exp.category, 0) + exp.amount
    return render_template('summary.html', total=total, categories=categories)

def get_monthly_total(user_id):
    now = datetime.now()
    expenses = Expense.query.filter_by(user_id=user_id).filter(
        Expense.timestamp.month == now.month,
        Expense.timestamp.year == now.year
    ).all()
    return sum(exp.amount for exp in expenses)

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)
