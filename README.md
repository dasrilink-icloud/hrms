# HRMS Project for Saudi Arabia
Developed with ❤️ by Mudassar Shahzad

## Overview

This HRMS application is built with Django 6.0.4 and provides bilingual Arabic/English support, Saudi-specific employee workflows, and administrative tools for managing employees, departments, vehicles, attendance, and salaries.

## Requirements

- Python 3.11+
- Django 6.0.4
- django-crispy-forms
- crispy-bootstrap5
- django-extensions
- sqlparse
- tzdata

## Setup Instructions

### Quick Setup (Recommended)
Run the setup script:
```powershell
.\setup.ps1
```

### Manual Setup

1. Create a virtual environment:
```powershell
python -m venv .venv
```

2. Activate the virtual environment:
```powershell
.\.venv\Scripts\Activate
```

3. Install dependencies:
```powershell
pip install -r requirements.txt
```

4. Run migrations:
```powershell
python manage.py makemigrations
python manage.py migrate
```

5. Create a superuser:
```powershell
python manage.py createsuperuser
```

6. Start the development server:
```powershell
python manage.py runserver
```

## Features

- **Bilingual Support**: Full Arabic/English interface with RTL/LTR support
- **Employee Management**: Comprehensive employee profiles with Saudi-specific fields and localization
- **Attendance Tracking**: Intelligent punch processing with multiple punch support
- **Salary Management**: Automated salary calculations
- **Department Management**: Organize employees by department and job title
- **Vehicle Management**: Track company vehicle assignments and management
- **Timing Schedules**: Flexible work shift scheduling with grace periods
- **Arabic Translations**: Full Arabic translations for forms and detail views

## Documentation

- [Attendance System](ATTENDANCE_SYSTEM.md) - Detailed guide on how the intelligent punch processing works
- [Project Structure](PROJECT_STRUCTURE.md) - Overview of the project layout

---

# Production Deployment Guide

## Overview
This guide walks you through deploying the HRMS application on a small office server (3-4 users). The setup uses Windows Server or a local Windows machine.

## System Requirements

**Server Hardware:**
- Processor: Intel i5 or better (or equivalent)
- RAM: 4GB minimum (8GB recommended)
- Storage: 50GB free space (SSD recommended)
- Network: Stable internet connection

**Software Requirements:**
- Windows Server 2019+ OR Windows 10/11 Pro
- Python 3.11+
- Microsoft SQL Server 2019+ OR SQLite (included)
- Apache/IIS (optional, for production HTTP server)

---

## Step 1: Server Preparation

### 1.1 Update Windows
1. Click **Start** → **Settings** → **Update & Security**
2. Click **Check for updates**
3. Install all available updates and restart if needed

### 1.2 Install Python 3.11+
1. Download from [python.org](https://www.python.org/downloads/)
2. Run the installer
3. **IMPORTANT**: Check **"Add Python to PATH"** during installation
4. Click **"Install Now"**
5. Verify installation in PowerShell:
   ```powershell
   python --version
   ```

### 1.3 Install Git (Optional but Recommended)
1. Download from [git-scm.com](https://git-scm.com/)
2. Run installer with default settings
3. Restart your computer

---

## Step 2: Deploy Application Files

### 2.1 Copy Project to Server
1. Copy the entire HRMS project folder to the server (e.g., `C:\HRMS`)
2. Ensure the path has no spaces for easier access

### 2.2 Verify Folder Structure
Open PowerShell and navigate to the project:
```powershell
cd C:\HRMS
dir
```
You should see: `apps/`, `hrms/`, `templates/`, `static/`, `manage.py`, `requirements.txt`, etc.

---

## Step 3: Setup Python Virtual Environment

### 3.1 Create Virtual Environment
```powershell
cd C:\HRMS
python -m venv .venv
```

### 3.2 Activate Virtual Environment
```powershell
.venv\Scripts\Activate.ps1
```

**Note:** You should see `(.venv)` at the start of your PowerShell prompt.

### 3.3 Upgrade pip
```powershell
python -m pip install --upgrade pip
```

---

## Step 4: Install Dependencies

### 4.1 Install Required Packages
```powershell
pip install -r requirements.txt
```

Wait for installation to complete (2-5 minutes).

### 4.2 Verify Installation
```powershell
pip list
```

You should see Django 6.0.4 and other packages listed.

---

## Step 5: Configure Database

### 5.1 Initialize Database
Run migrations to create database tables:
```powershell
python manage.py makemigrations
python manage.py migrate
```

### 5.2 Create Static Files
```powershell
python manage.py collectstatic --noinput
```

---

## Step 6: Create Admin User

### 6.1 Create Superuser Account
```powershell
python manage.py createsuperuser
```

Follow the prompts:
- **Username**: Enter admin username (e.g., `admin`)
- **Email**: Enter your email
- **Password**: Enter a strong password (min 8 characters)
- **Confirm Password**: Re-enter the password

**Example:**
```
Username: admin
Email address: admin@company.com
Password: SecurePassword123!
Password (again): SecurePassword123!
```

---

## Step 7: Test Application Locally

### 7.1 Start Development Server
```powershell
python manage.py runserver 0.0.0.0:8000
```

### 7.2 Access Application
1. Open web browser (Chrome, Firefox, Edge)
2. Go to: `http://localhost:8000`
3. Login with superuser credentials

### 7.3 Verify Features
- Check dashboard loads
- Verify bilingual support (Arabic/English)
- Test menu navigation
- Check admin panel at `http://localhost:8000/admin`

**To stop the server:** Press `Ctrl + C` in PowerShell

---

## Step 8: Create User Accounts for Office Staff

### 8.1 Access Admin Panel
1. Navigate to `http://localhost:8000/admin`
2. Login with superuser account

### 8.2 Create User Accounts
1. Click **Users** in the admin panel
2. Click **Add User** button
3. Enter username (e.g., `employee1`)
4. Enter and confirm password
5. Click **Save**
6. Assign permissions:
   - Check appropriate permissions based on role
   - HR Manager: Can view all data
   - Employee: Limited access to own records
7. Click **Save** again

### 8.3 Repeat for All Staff
Create accounts for 3-4 staff members:
- HR Manager (full access)
- Department Supervisor (restricted access)
- Employee 1 & 2 (limited access)

---

## Step 9: Setup for Continuous Operation

### 9.1 Create Startup Batch File
Create a file named `start_hrms.bat` in `C:\HRMS`:

```batch
@echo off
cd C:\HRMS
call .venv\Scripts\activate.bat
python manage.py runserver 0.0.0.0:8000
pause
```

### 9.2 Create Windows Scheduled Task (Auto-Start)
1. Open **Task Scheduler** (search in Start menu)
2. Click **Create Basic Task**
3. Name: "Start HRMS"
4. Trigger: Select "At system startup"
5. Action: "Start a program" → Select `start_hrms.bat`
6. Click **Finish**

---

## Step 10: Configure for Network Access

### 10.1 Find Server IP Address
```powershell
ipconfig
```
Look for IPv4 Address (e.g., 192.168.x.x)

### 10.2 Access from Other Computers
On other office computers, open browser and go to:
```
http://[SERVER_IP]:8000
```
Replace `[SERVER_IP]` with the server's actual IP address.

### 10.3 Update Django Settings (for production)
Edit `hrms/settings.py`:

1. Find the `ALLOWED_HOSTS` line
2. Change it to:
```python
ALLOWED_HOSTS = ['*']  # Allows all IPs (for small office)
```

3. Find `DEBUG` setting
4. For production, set to:
```python
DEBUG = False
```

5. Save the file

---

## Step 11: Setup Backup Strategy

### 11.1 Backup Database Daily
Create a batch file `backup_hrms.bat`:

```batch
@echo off
cd C:\HRMS
for /f "tokens=2-4 delims=/ " %%a in ('date /t') do (set mydate=%%c-%%a-%%b)
set folder=C:\HRMS\backups
if not exist %folder% mkdir %folder%
copy db.sqlite3 %folder%\db.sqlite3.%mydate%.bak
echo Backup completed: %mydate%
pause
```

### 11.2 Schedule Daily Backups
1. Open **Task Scheduler**
2. Create Basic Task: "HRMS Daily Backup"
3. Trigger: "Daily" at 5:00 PM
4. Action: Run `backup_hrms.bat`

---

## Step 12: Troubleshooting Common Issues

### Issue: "Python is not recognized"
**Solution:** 
- Reinstall Python with "Add Python to PATH" checked
- Restart PowerShell

### Issue: "Module not found" when starting server
**Solution:**
- Ensure virtual environment is activated (you see `.venv` in prompt)
- Run: `pip install -r requirements.txt` again

### Issue: "Port 8000 is already in use"
**Solution:**
- Use different port: `python manage.py runserver 0.0.0.0:8001`
- Or kill existing process:
  ```powershell
  netstat -ano | findstr :8000
  taskkill /PID [PID_NUMBER] /F
  ```

### Issue: Database locked errors
**Solution:**
- Stop the server (Ctrl + C)
- Wait 10 seconds
- Restart the server

### Issue: Static files not loading (CSS/Images broken)
**Solution:**
- Run: `python manage.py collectstatic --clear --noinput`
- Restart the server

---

## Step 13: Maintenance Schedule

### Daily
- Monitor application performance
- Check if users report any issues

### Weekly
- Verify backups are being created
- Check server disk space

### Monthly
- Review user activity logs
- Update any packages: `pip install --upgrade -r requirements.txt`
- Clean up old backup files

---

## Step 14: Quick Reference - Daily Operations

### Starting the Application
```powershell
cd C:\HRMS
.venv\Scripts\Activate.ps1
python manage.py runserver 0.0.0.0:8000
```

### Accessing the Application
- **Local:** `http://localhost:8000`
- **From other computers:** `http://[SERVER_IP]:8000`
- **Admin panel:** `http://[SERVER_IP]:8000/admin`

### Stopping the Application
- Press `Ctrl + C` in PowerShell

### Creating Database Backup
```powershell
Copy-Item db.sqlite3 "db.sqlite3.backup.$(Get-Date -Format 'yyyy-MM-dd').bak"
```

---

## Support & Documentation

- **Attendance System Details:** See [ATTENDANCE_SYSTEM.md](ATTENDANCE_SYSTEM.md)
- **Project Architecture:** See [PROJECT_STRUCTURE.md](PROJECT_STRUCTURE.md)
- **Django Documentation:** [docs.djangoproject.com](https://docs.djangoproject.com/)
- **Common Issues:** See Step 12 - Troubleshooting above

---

## Security Notes for Small Office

1. **Strong Passwords**: Ensure all user passwords are strong (8+ characters, mixed case, numbers)
2. **Regular Backups**: Keep daily backups on external drive
3. **Access Control**: Only give admin access to trusted users
4. **Network Security**: Keep server on isolated office network
5. **Regular Updates**: Install Windows updates monthly
6. **Antivirus**: Ensure Windows Defender is active

---

For additional support, contact your system administrator or refer to the documentation files included in this project.
