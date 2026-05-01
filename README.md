# Resort Booking System

A modern resort booking website built with Django backend and responsive frontend, configured for Laragon with MySQL database.

## 🚀 Quick Setup for Laragon

### Prerequisites
- Laragon installed and running
- MySQL service started in Laragon
- Python 3.8+ installed

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Setup MySQL Database
```bash
python setup_mysql_db.py
```

### 3. Complete Project Setup
```bash
python setup.py
```

### 4. Start Development Server
```bash
python manage.py runserver
```

### 5. Access Your Website
- **Main Website**: http://localhost:8000/
- **Admin Panel**: http://localhost:8000/admin/
- **Login**: admin / admin123

## 🏖️ Features

- **Room Management**: Different room types (Cottage, Big Kubo, Gazebo, Single Room, Twin Bed, Family Room, Karaoke)
- **Online Booking**: Real-time booking system with date validation
- **Enhanced Calendar View**: Monitor check-ins, check-outs, and facility availability
- **Facility Capacity Tracking**: Set and track available units per facility (e.g., 10 cottages)
- **Responsive Design**: Works on desktop, tablet, and mobile devices
- **Admin Panel**: Comprehensive admin panel for managing rooms, bookings, and customers
- **Customer Dashboard**: Customers can view their booking history and status
- **Discount System**: Room-specific and admin-applied discounts
- **MySQL Database**: Production-ready database setup
- **Reservation Wizard**: Step-by-step booking process

## 📅 Calendar Features

The enhanced booking calendar provides:

### Visual Tracking
- **Check-in Indicators**: Green badges (✓) show number of check-ins per day
- **Check-out Indicators**: Yellow badges (✗) show number of check-outs per day
- **Facility Occupancy**: Real-time tracking of booked units vs. available units
- **Color-coded Status**: Different colors for confirmed, pending, cancelled bookings

### Capacity Management
- **Facility Summary Panel**: Overview of all facilities and their total capacity
- **Per-Day Breakdown**: See exactly how many units are booked for each facility
- **Overbooking Warnings**: Red indicators when facilities reach or exceed capacity
- **Progress Bars**: Visual representation of occupancy levels

### Day Details Modal
Click any day to see:
- Summary of check-ins and check-outs
- Facility-by-facility occupancy breakdown
- Complete list of bookings with guest details
- Direct links to booking management

### Setup Facility Capacity
```bash
# Set default unit counts for all facilities
python manage.py set_facility_units

# Or manually edit in Admin Panel → Rooms → Edit → Total Units field
```

See [CALENDAR_FEATURES.md](CALENDAR_FEATURES.md) for detailed documentation.

## 🏨 Room Types & Pricing

- **Cottage**: Outdoor accommodation, customizable pricing
- **Big Kubo**: Large traditional hut, customizable pricing
- **Gazebo Area**: Open-air space for gatherings
- **Single Room**: Individual room, up to 2 guests
- **Twin Bed Room**: Two beds, up to 2 guests
- **Family Room**: Spacious room, up to 4-6 guests
- **Karaoke**: Entertainment room with karaoke system

Each facility type can have multiple units (e.g., 10 cottages, 5 gazebos) that are tracked independently in the calendar system.

## 🛠️ Manual Setup (Alternative)

If you prefer step-by-step setup:

1. **Install dependencies**: `pip install -r requirements.txt`
2. **Create database**: `python setup_mysql_db.py`
3. **Run migrations**: `python manage.py migrate`
4. **Create sample data**: `python create_sample_data.py`
5. **Create superuser**: `python create_superuser.py`
6. **Start server**: `python manage.py runserver`

## 📁 Project Structure

```
resort_booking/
├── bookings/              # Main Django app
│   ├── models.py         # Room & Booking models
│   ├── views.py          # Web views & API endpoints
│   ├── admin.py          # Admin interface
│   └── urls.py           # URL routing
├── resort_booking/        # Django project settings
│   ├── settings.py       # Database & app configuration
│   └── urls.py           # Main URL configuration
├── templates/             # HTML templates
│   ├── base.html         # Base template
│   ├── home.html         # Homepage
│   ├── rooms.html        # Room listings
│   └── room_detail.html  # Room details & booking
├── static/               # CSS, JS, images
│   ├── css/style.css     # Main stylesheet
│   └── js/               # JavaScript files
├── .env                  # Environment variables
└── manage.py             # Django management
```

## 🔧 Database Configuration

The system uses MySQL with the following default settings:
- **Database**: resort_booking
- **Host**: 127.0.0.1
- **Port**: 3306
- **User**: root
- **Password**: (empty for Laragon default)

You can modify these settings in the `.env` file.

## 🌐 API Endpoints

- `GET /` - Home page with featured rooms
- `GET /rooms/` - All available rooms
- `GET /rooms/<id>/` - Room details and booking form
- `POST /api/bookings/` - Create new booking

## 🎨 Technologies Used

- **Backend**: Django 6.0, Django REST Framework
- **Database**: MySQL 8.0 (via Laragon)
- **Frontend**: HTML5, CSS3, JavaScript (Vanilla)
- **Styling**: Custom responsive CSS
- **Development**: Laragon local development environment

## 🔒 Security Features

- CSRF protection on all forms
- Input validation and sanitization
- Secure database connections
- Environment-based configuration

## 📱 Responsive Design

The website is fully responsive and works perfectly on:
- Desktop computers
- Tablets
- Mobile phones
- All modern browsers

## 🎯 Next Steps

1. Add your resort's background images to `/static/images/`
2. Customize colors and branding in `/static/css/style.css`
3. Add more room photos via the admin panel
4. Configure email settings for booking confirmations
5. Set up payment integration (Stripe, PayPal, etc.)

---

**Enjoy your new resort booking system! 🏖️**
