"""
Dashboard Routes - user booking history and cancellation
"""
from flask import Blueprint, render_template, redirect, url_for, flash, request
from services import dynamodb_service as db
from services import sns_service as sns
from services import auth_service as auth

dashboard_bp = Blueprint('dashboard', __name__)


@dashboard_bp.route('/dashboard')
def dashboard():
    if not auth.is_logged_in():
        flash('Please log in to view your dashboard.', 'info')
        return redirect(url_for('auth.login'))

    user = auth.current_user()
    bookings = db.get_bookings_for_user(user['email'])

    upcoming = [b for b in bookings if b.get('status') == 'confirmed']
    past = [b for b in bookings if b.get('status') == 'cancelled']

    return render_template(
        'dashboard.html',
        user=user,
        upcoming=upcoming,
        past=past,
        all_bookings=bookings,
    )


@dashboard_bp.route('/cancel_booking', methods=['POST'])
def cancel_booking():
    if not auth.is_logged_in():
        return redirect(url_for('auth.login'))

    booking_id = request.form.get('booking_id')
    user = auth.current_user()

    if not booking_id:
        flash('Invalid request.', 'error')
        return redirect(url_for('dashboard.dashboard'))

    booking = db.get_booking(booking_id)
    if not booking or booking.get('email') != user['email']:
        flash('Booking not found or access denied.', 'error')
        return redirect(url_for('dashboard.dashboard'))

    if booking.get('status') == 'cancelled':
        flash('This booking is already cancelled.', 'info')
        return redirect(url_for('dashboard.dashboard'))

    success = db.cancel_booking(booking_id)
    if success:
        # Send cancellation notification
        sns.publish_booking_notification(booking, user['email'], action='cancelled')
        flash(f'Booking {booking_id} has been cancelled. A confirmation email has been sent.', 'success')
    else:
        flash('Unable to cancel booking. Please try again.', 'error')

    return redirect(url_for('dashboard.dashboard'))
