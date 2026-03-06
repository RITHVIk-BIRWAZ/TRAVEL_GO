"""
Auth Routes - /auth/register, /auth/login, /auth/logout
"""
from flask import Blueprint, render_template, request, redirect, url_for, flash
from services import dynamodb_service as db
from services import auth_service as auth

auth_bp = Blueprint('auth', __name__, url_prefix='/auth')


@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if auth.is_logged_in():
        return redirect(url_for('dashboard.dashboard'))

    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        confirm = request.form.get('confirm_password', '')

        if not all([name, email, password, confirm]):
            flash('All fields are required.', 'error')
            return render_template('register.html')

        if password != confirm:
            flash('Passwords do not match.', 'error')
            return render_template('register.html')

        if len(password) < 6:
            flash('Password must be at least 6 characters.', 'error')
            return render_template('register.html')

        hashed = auth.hash_password(password)
        success = db.create_user(email, name, hashed)

        if not success:
            flash('An account with this email already exists.', 'error')
            return render_template('register.html')

        flash('Registration successful! Please log in.', 'success')
        return redirect(url_for('auth.login'))

    return render_template('register.html')


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if auth.is_logged_in():
        return redirect(url_for('dashboard.dashboard'))

    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')

        user = db.get_user(email)
        if not user or not auth.verify_password(password, user['password']):
            flash('Invalid email or password.', 'error')
            return render_template('login.html')

        auth.login_user(user)
        db.increment_login_count(email)
        flash(f"Welcome back, {user['name']}!", 'success')
        return redirect(url_for('dashboard.dashboard'))

    return render_template('login.html')


@auth_bp.route('/logout')
def logout():
    auth.logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('auth.login'))
