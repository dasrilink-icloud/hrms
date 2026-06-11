# Project Structure

This file provides a high-level overview of the HRMS project structure.

```
hrms/
├── apps/
│   ├── accounts/          # User authentication and accounts
│   ├── attendance/        # Attendance tracking and imports
│   ├── core/              # Core app with middleware and context processors
│   ├── departments/       # Department and job title management
│   ├── employees/         # Employee profiles and management
│   ├── salaries/          # Salary calculations and management
│   └── vehicles/          # Company vehicle assignments
├── hrms/                  # Main Django project settings
├── media/                 # Uploaded files (photos, etc.)
├── static/                # Static assets (CSS, JS, images)
├── templates/             # HTML templates
├── db.sqlite3             # SQLite database
├── manage.py              # Django management script
├── requirements.txt       # Python dependencies
├── setup.ps1              # Automated setup script
├── README.md              # Project documentation
└── PROJECT_STRUCTURE.md   # This file
```

## Apps Overview

- **accounts**: Handles user authentication and account management.
- **attendance**: Manages employee attendance, timing schedules, and data imports from .dat files.
- **core**: Contains shared middleware, context processors, and core views.
- **departments**: Defines departments and job titles.
- **employees**: Stores employee information, including Saudi-specific fields.
- **salaries**: Calculates and manages employee salaries.
- **vehicles**: Manages company vehicle assignments to employees.

Each app follows Django conventions with models, views, forms, URLs, admin configurations, and migrations.
        views.py
hrms/
    settings.py
    urls.py
    wsgi.py
lang_test.py
manage.py
media/
    employees/
        photos/
            Screenshot_2026-02-11_105008.png
README.md
requirements.txt
static/
    favicon.ico
templates/
    attendance/
        attendance_form.html
        attendance_list.html
        timing_schedule_form.html
        timing_schedule_list.html
    base.html
    core/
        dashboard.html
    departments/
        department_confirm_delete.html
        department_form.html
        department_list.html
        job_title_confirm_delete.html
        job_title_form.html
        job_title_list.html
    employees/
        employee_confirm_delete.html
        employee_detail.html
        employee_form.html
        employee_list.html
    salaries/
        salary_detail.html
        salary_form.html
        salary_list.html
    vehicles/
        vehicle_confirm_delete.html
        vehicle_form.html
        vehicle_list.html
```
