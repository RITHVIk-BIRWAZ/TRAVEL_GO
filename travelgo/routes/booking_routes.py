"""
Booking Routes - search, seat selection, book, and cancel
"""
import random
import string
from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash, session

from services import dynamodb_service as db
from services import sns_service as sns
from services import auth_service as auth

booking_bp = Blueprint('booking', __name__)


# ─── Travel data (simulated) ──────────────────────────────────────────────────

BUS_ROUTES = [
    {'id': 'B1', 'name': 'Royal Express', 'source': 'Mumbai', 'destination': 'Pune', 'departure': '06:00', 'arrival': '08:30', 'price': 350, 'seats': 40, 'type': 'AC Sleeper'},
    {'id': 'B2', 'name': 'City Connect', 'source': 'Mumbai', 'destination': 'Pune', 'departure': '09:00', 'arrival': '11:30', 'price': 250, 'seats': 40, 'type': 'Non-AC'},
    {'id': 'B3', 'name': 'Night Rider', 'source': 'Delhi', 'destination': 'Jaipur', 'departure': '22:00', 'arrival': '05:00', 'price': 500, 'seats': 36, 'type': 'AC Sleeper'},
    {'id': 'B4', 'name': 'Shivneri', 'source': 'Mumbai', 'destination': 'Nashik', 'departure': '07:30', 'arrival': '11:00', 'price': 320, 'seats': 40, 'type': 'AC'},
    {'id': 'B5', 'name': 'Himsagar', 'source': 'Bangalore', 'destination': 'Chennai', 'departure': '20:00', 'arrival': '05:00', 'price': 600, 'seats': 36, 'type': 'AC Sleeper'},
    {'id': 'B6', 'name': 'Metro Link', 'source': 'Hyderabad', 'destination': 'Bangalore', 'departure': '08:00', 'arrival': '16:00', 'price': 700, 'seats': 40, 'type': 'AC'},
    {'id': 'B7', 'name': 'Coastal Express', 'source': 'Chennai', 'destination': 'Coimbatore', 'departure': '07:00', 'arrival': '12:00', 'price': 400, 'seats': 40, 'type': 'AC'},
    {'id': 'B8', 'name': 'Rajdhani Bus', 'source': 'Delhi', 'destination': 'Agra', 'departure': '06:30', 'arrival': '09:30', 'price': 280, 'seats': 40, 'type': 'Non-AC'},
]

TRAIN_ROUTES = [
    {'id': 'T1', 'name': 'Rajdhani Express', 'source': 'Delhi', 'destination': 'Mumbai', 'departure': '16:30', 'arrival': '08:45', 'price': 1800, 'seats': 72, 'class': '3A'},
    {'id': 'T2', 'name': 'Shatabdi Express', 'source': 'Delhi', 'destination': 'Amritsar', 'departure': '07:45', 'arrival': '13:00', 'price': 1200, 'seats': 78, 'class': 'CC'},
    {'id': 'T3', 'name': 'Duronto Express', 'source': 'Mumbai', 'destination': 'Kolkata', 'departure': '11:05', 'arrival': '09:30', 'price': 2100, 'seats': 72, 'class': '3A'},
    {'id': 'T4', 'name': 'Vande Bharat', 'source': 'Chennai', 'destination': 'Bangalore', 'departure': '06:00', 'arrival': '10:30', 'price': 900, 'seats': 80, 'class': 'CC'},
    {'id': 'T5', 'name': 'Karnataka Express', 'source': 'Delhi', 'destination': 'Bangalore', 'departure': '20:00', 'arrival': '04:30', 'price': 2500, 'seats': 72, 'class': '2A'},
    {'id': 'T6', 'name': 'Coromandel Express', 'source': 'Kolkata', 'destination': 'Chennai', 'departure': '14:30', 'arrival': '18:45', 'price': 1900, 'seats': 72, 'class': '3A'},
    {'id': 'T7', 'name': 'Gatimaan Express', 'source': 'Delhi', 'destination': 'Agra', 'departure': '08:10', 'arrival': '09:50', 'price': 750, 'seats': 80, 'class': 'CC'},
    {'id': 'T8', 'name': 'Deccan Express', 'source': 'Mumbai', 'destination': 'Hyderabad', 'departure': '17:00', 'arrival': '10:00', 'price': 1600, 'seats': 72, 'class': '3A'},
]

FLIGHT_ROUTES = [
    {'id': 'F1', 'name': 'IndiGo 6E-201', 'source': 'Delhi', 'destination': 'Mumbai', 'departure': '06:00', 'arrival': '08:10', 'price': 4500, 'seats': 180, 'class': 'Economy'},
    {'id': 'F2', 'name': 'Air India AI-101', 'source': 'Mumbai', 'destination': 'Bangalore', 'departure': '09:00', 'arrival': '10:45', 'price': 5200, 'seats': 150, 'class': 'Economy'},
    {'id': 'F3', 'name': 'Vistara UK-801', 'source': 'Delhi', 'destination': 'Kolkata', 'departure': '11:00', 'arrival': '13:20', 'price': 6000, 'seats': 120, 'class': 'Business'},
    {'id': 'F4', 'name': 'SpiceJet SG-112', 'source': 'Chennai', 'destination': 'Delhi', 'departure': '07:30', 'arrival': '10:15', 'price': 5800, 'seats': 180, 'class': 'Economy'},
    {'id': 'F5', 'name': 'IndiGo 6E-502', 'source': 'Hyderabad', 'destination': 'Mumbai', 'departure': '14:00', 'arrival': '15:50', 'price': 4200, 'seats': 180, 'class': 'Economy'},
    {'id': 'F6', 'name': 'Air India AI-505', 'source': 'Kolkata', 'destination': 'Delhi', 'departure': '08:30', 'arrival': '11:00', 'price': 5500, 'seats': 150, 'class': 'Economy'},
    {'id': 'F7', 'name': 'Vistara UK-305', 'source': 'Mumbai', 'destination': 'Chennai', 'departure': '15:00', 'arrival': '17:00', 'price': 5000, 'seats': 120, 'class': 'Economy'},
    {'id': 'F8', 'name': 'SpiceJet SG-800', 'source': 'Delhi', 'destination': 'Goa', 'departure': '10:00', 'arrival': '12:30', 'price': 4800, 'seats': 180, 'class': 'Economy'},
]

HOTELS = [
    {'id': 'H1', 'name': 'The Taj Mahal Palace', 'city': 'Mumbai', 'category': 'Luxury', 'price_per_night': 25000, 'rating': 5, 'rooms': 15, 'amenities': 'Pool, Spa, Fine Dining, WiFi', 'image': '🏨'},
    {'id': 'H2', 'name': 'The Oberoi', 'city': 'Delhi', 'category': 'Luxury', 'price_per_night': 18000, 'rating': 5, 'rooms': 20, 'amenities': 'Pool, Gym, Restaurant, WiFi', 'image': '🏩'},
    {'id': 'H3', 'name': 'ITC Grand Chola', 'city': 'Chennai', 'category': 'Luxury', 'price_per_night': 15000, 'rating': 5, 'rooms': 18, 'amenities': 'Pool, Spa, 5 Restaurants, WiFi', 'image': '🏨'},
    {'id': 'H4', 'name': 'Budget Inn Comfort', 'city': 'Mumbai', 'category': 'Budget', 'price_per_night': 1200, 'rating': 3, 'rooms': 40, 'amenities': 'WiFi, AC, TV', 'image': '🏠'},
    {'id': 'H5', 'name': 'City Lodge Pune', 'city': 'Pune', 'category': 'Budget', 'price_per_night': 900, 'rating': 3, 'rooms': 35, 'amenities': 'WiFi, TV, Parking', 'image': '🏡'},
    {'id': 'H6', 'name': 'Backpacker\'s Den', 'city': 'Goa', 'category': 'Budget', 'price_per_night': 600, 'rating': 2, 'rooms': 50, 'amenities': 'WiFi, Common Area', 'image': '🏘️'},
    {'id': 'H7', 'name': 'Family Suites Bengaluru', 'city': 'Bangalore', 'category': 'Family', 'price_per_night': 5500, 'rating': 4, 'rooms': 30, 'amenities': 'Kids Pool, Restaurant, WiFi, Parking', 'image': '🏩'},
    {'id': 'H8', 'name': 'HomeStay Jaipur', 'city': 'Jaipur', 'category': 'Family', 'price_per_night': 3200, 'rating': 4, 'rooms': 25, 'amenities': 'Kitchen, WiFi, Garden, Parking', 'image': '🏡'},
    {'id': 'H9', 'name': 'Oyo Rooms Hyderabad', 'city': 'Hyderabad', 'category': 'Budget', 'price_per_night': 800, 'rating': 3, 'rooms': 60, 'amenities': 'WiFi, AC', 'image': '🏠'},
    {'id': 'H10', 'name': 'Leela Palace', 'city': 'Bangalore', 'category': 'Luxury', 'price_per_night': 22000, 'rating': 5, 'rooms': 12, 'amenities': 'Pool, Spa, Bar, Fine Dining, WiFi', 'image': '🏨'},
]

CITIES = sorted(set(
    [r['source'] for r in BUS_ROUTES + TRAIN_ROUTES + FLIGHT_ROUTES] +
    [r['destination'] for r in BUS_ROUTES + TRAIN_ROUTES + FLIGHT_ROUTES] +
    [h['city'] for h in HOTELS]
))


def _payment_ref():
    return 'PAY-' + ''.join(random.choices(string.ascii_uppercase + string.digits, k=10))


def _generate_seats(total: int, booked_count: int = 0) -> list:
    """Generate a seat map with some seats randomly pre-occupied."""
    taken = random.sample(range(1, total + 1), min(booked_count, total - 5))
    return [{'number': i, 'available': i not in taken} for i in range(1, total + 1)]


# ─── Routes ───────────────────────────────────────────────────────────────────

@booking_bp.route('/')
def home():
    return render_template('index.html', cities=CITIES, user=auth.current_user())


@booking_bp.route('/search')
def search():
    if not auth.is_logged_in():
        flash('Please log in to search.', 'info')
        return redirect(url_for('auth.login'))
    return render_template('search.html', cities=CITIES, user=auth.current_user())


@booking_bp.route('/search/results')
def search_results():
    if not auth.is_logged_in():
        flash('Please log in.', 'info')
        return redirect(url_for('auth.login'))

    travel_type = request.args.get('type', 'bus').lower()
    source = request.args.get('source', '').strip()
    destination = request.args.get('destination', '').strip()
    date = request.args.get('date', '')
    budget = request.args.get('budget', '')
    category = request.args.get('category', '')
    city = request.args.get('city', '')

    if travel_type == 'hotel':
        results = HOTELS[:]
        if city:
            results = [h for h in results if h['city'].lower() == city.lower()]
        if category:
            results = [h for h in results if h['category'].lower() == category.lower()]
        if budget:
            try:
                budget_val = int(budget)
                results = [h for h in results if h['price_per_night'] <= budget_val]
            except ValueError:
                pass
        return render_template(
            'hotel_results.html',
            hotels=results,
            city=city,
            category=category,
            user=auth.current_user(),
            today=datetime.now().strftime('%Y-%m-%d'),
        )

    data_map = {'bus': BUS_ROUTES, 'train': TRAIN_ROUTES, 'flight': FLIGHT_ROUTES}
    all_routes = data_map.get(travel_type, BUS_ROUTES)

    results = all_routes[:]
    if source:
        results = [r for r in results if r['source'].lower() == source.lower()]
    if destination:
        results = [r for r in results if r['destination'].lower() == destination.lower()]
    if budget:
        try:
            budget_val = int(budget)
            results = [r for r in results if r['price'] <= budget_val]
        except ValueError:
            pass

    return render_template(
        'results.html',
        results=results,
        travel_type=travel_type,
        source=source,
        destination=destination,
        date=date,
        user=auth.current_user(),
    )


@booking_bp.route('/select-seats/<travel_type>/<route_id>')
def seat_selection(travel_type, route_id):
    if not auth.is_logged_in():
        return redirect(url_for('auth.login'))

    data_map = {'bus': BUS_ROUTES, 'train': TRAIN_ROUTES, 'flight': FLIGHT_ROUTES}
    routes = data_map.get(travel_type, [])
    route = next((r for r in routes if r['id'] == route_id), None)
    if not route:
        flash('Route not found.', 'error')
        return redirect(url_for('booking.search'))

    date = request.args.get('date', datetime.now().strftime('%Y-%m-%d'))
    booked_roughly = random.randint(5, min(20, route['seats'] - 5))
    seats = _generate_seats(route['seats'], booked_roughly)

    return render_template(
        'seat_selection.html',
        route=route,
        travel_type=travel_type,
        seats=seats,
        date=date,
        user=auth.current_user(),
    )


@booking_bp.route('/book/summary', methods=['GET', 'POST'])
def booking_summary():
    if not auth.is_logged_in():
        return redirect(url_for('auth.login'))

    if request.method == 'POST':
        # Store form data in session for confirmation
        session['pending_booking'] = {
            'type': request.form.get('type'),
            'name': request.form.get('name'),
            'source': request.form.get('source'),
            'destination': request.form.get('destination'),
            'date': request.form.get('date'),
            'seat': request.form.get('seat'),
            'price': request.form.get('price'),
            'details': request.form.get('details', ''),
        }

    pending = session.get('pending_booking')
    if not pending:
        flash('No booking in progress.', 'error')
        return redirect(url_for('booking.search'))

    return render_template('booking_summary.html', booking=pending, user=auth.current_user())


@booking_bp.route('/book/confirm', methods=['POST'])
def confirm_booking():
    if not auth.is_logged_in():
        return redirect(url_for('auth.login'))

    pending = session.get('pending_booking')
    if not pending:
        flash('Session expired. Please search again.', 'error')
        return redirect(url_for('booking.search'))

    payment_method = request.form.get('payment_method', 'UPI')
    user = auth.current_user()

    booking_data = {
        'email': user['email'],
        'type': pending.get('type'),
        'source': pending.get('source', ''),
        'destination': pending.get('destination', ''),
        'date': pending.get('date'),
        'seat': pending.get('seat', ''),
        'details': pending.get('details', pending.get('name', '')),
        'price': pending.get('price'),
        'payment_method': payment_method,
        'payment_reference': _payment_ref(),
    }

    booking_id = db.create_booking(booking_data)
    booking_data['booking_id'] = booking_id

    # Send SNS notification
    sns.publish_booking_notification(booking_data, user['email'], action='confirmed')

    session.pop('pending_booking', None)
    flash(f'Booking confirmed! ID: {booking_id}. A confirmation email has been sent.', 'success')
    return redirect(url_for('dashboard.dashboard'))


@booking_bp.route('/book/hotel', methods=['POST'])
def book_hotel():
    if not auth.is_logged_in():
        return redirect(url_for('auth.login'))

    hotel_id = request.form.get('hotel_id')
    hotel = next((h for h in HOTELS if h['id'] == hotel_id), None)
    if not hotel:
        flash('Hotel not found.', 'error')
        return redirect(url_for('booking.search'))

    nights = int(request.form.get('nights', 1))
    checkin = request.form.get('checkin', datetime.now().strftime('%Y-%m-%d'))
    room_type = request.form.get('room_type', 'Standard')
    total_price = hotel['price_per_night'] * nights

    session['pending_booking'] = {
        'type': 'hotel',
        'name': hotel['name'],
        'source': hotel['city'],
        'destination': hotel['city'],
        'date': checkin,
        'seat': f"{room_type} Room ({nights} night{'s' if nights > 1 else ''})",
        'price': total_price,
        'details': f"{hotel['name']} - {hotel['category']} - {hotel['amenities']}",
    }
    return redirect(url_for('booking.booking_summary'))
