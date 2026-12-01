# HOMIGO – Hostel Management System

**Your Hostel, Simplified.**

HOMIGO is a web-based hostel management system developed to simplify and organize everyday hostel activities. It provides a centralized platform for hostelers and wardens to manage essential hostel operations efficiently.

The system is built using Python Flask, SQLite, HTML, CSS and Bootstrap.

## Problem Statement

Traditional hostel management often relies on manual records and scattered communication for handling daily activities. This can make it difficult to track meal preferences, fee payments, complaints and important announcements.

HOMIGO aims to bring these activities together into a single, user-friendly digital platform.

## Features

### 1. Hosteler Module
- View daily food menus.
- Check hostel cleaning schedules.
- View important announcements.
- Submit and track complaints.
- Opt out of meals for selected dates.
- View monthly fee estimates and generated bills.
- Check payment status and fee history.

### 2. Warden Module
- Manage hosteler accounts.
- Add and update daily food menus.
- Manage cleaning schedules.
- Post important announcements.
- View and update hosteler complaints.
- Configure meal rates and fixed hostel charges.
- Generate monthly fee bills.
- Mark fee payments as completed.
- View pending payments through the defaulters list.

### 3. Access Control
- Separate login access for hostelers and wardens.
- Role-based authorization for protected pages.
- Password hashing for secure password storage.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| Flask | Web application framework |
| SQLite | Database management |
| HTML | Webpage structure |
| CSS | Styling and layout |
| Bootstrap | Responsive user interface |
| Jinja2 | Dynamic HTML templates |

## Project Structure


hostel-management/
│
├── app.py
├── init_db.py
├── schema.sql
├── requirements.txt
├── README.md
├── .gitignore
│
├── static/
│   └── css/
│       └── style.css
│
└── templates/
    ├── base.html
    ├── login.html
    ├── dashboard.html
    ├── announcements.html
    ├── announcement_new.html
    ├── cleaning.html
    ├── cleaning_edit.html
    ├── complaints.html
    ├── complaint_new.html
    ├── defaulters.html
    ├── fees_admin.html
    ├── fee_breakdown.html
    ├── hostelers.html
    ├── menu.html
    ├── menu_edit.html
    ├── my_fees.html
    └── optouts.html
## Installation and Setup

Follow these steps to run HOMIGO on your local machine.

### Prerequisites
- Python installed on your computer.
- Git installed on your computer.

### Steps

**1. Clone the repository**

```bash
git clone -b day4-7-backend https://github.com/Nehaignites/hostel-management.git
```

**2. Navigate to the project folder**

```bash
cd hostel-management
```

**3. Create a virtual environment**

```bash
python -m venv venv
```

**4. Activate the virtual environment (Windows)**

```bash
venv\Scripts\activate
```

**5. Install the required dependencies**

```bash
pip install -r requirements.txt
```

**6. Initialize the database**

```bash
python init_db.py
```

**7. Run the application**

```bash
python app.py
```

**8. Open the application**

Visit the following address in your web browser:

`http://127.0.0.1:5000`

## Demo Login Credentials

| Role | Email | Password |
|---|---|---|
| Warden | warden@hostel.com | warden123 |
| Hosteler | neha@hostel.com | pass123 |

## Fee Calculation

HOMIGO calculates monthly hostel fees based on the number of meals consumed, the per-meal rate and a fixed hostel charge.

The calculation follows this formula:

**Total Fee = (Meals Consumed × Per-Meal Rate) + Fixed Charge**

Where:

- Total available meals = Number of days in the month × 4.
- Meals consumed = Total available meals − Meals opted out of.
- Per-meal rate and fixed charge are configured by the warden.

### Meal Opt-outs

Hostelers can opt out of meals for selected dates. These opt-outs are considered when calculating the monthly fee estimate.

Once a monthly bill is generated, its amount is saved as a snapshot. Later changes to meal opt-outs or rates do not automatically alter an already-generated bill.

## Future Scope

HOMIGO can be further enhanced by introducing additional features to improve hostel facility management, communication and security.

1. **Washing Machine Slot Booking:** A booking system can be introduced to allow hostelers to reserve specific washing machine time slots. It can display available and booked slots, helping prevent overcrowding and scheduling conflicts.

2. **Instant Complaint Notifications:** An instant notification system can alert the warden whenever a hosteler submits a complaint, enabling quicker responses and timely resolution of issues.

3. **AI-Based Chatbot and Reminder System:** An interactive chatbot can assist hostelers with common queries and facility-related information. It can also provide availability updates and reminders, such as notifying residents when a washing machine slot becomes available.

4. **Hostel Entry and Exit Management:** An ID-based scanning system can record the date and time of hostelers' entry and exit, helping maintain organized movement records and improve hostel security.

5. **Courier Management System:** A courier management feature can help wardens record incoming packages and notify the concerned hosteler when their parcel arrives for collection.

## Project Team

HOMIGO was developed as a collaborative project by the following team members:

1. **Neha S** - Member 1 | Roll No. 51 EC1
2. **Annmary George** - Member 2 | Roll No. 15 EC1
3. **Anna Rani Roy** - Member 3 | Roll No. 14 EC1
4. **Revathi P V** - Member 4 | Roll No. 56 EC1