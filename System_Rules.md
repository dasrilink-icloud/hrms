# HRMS System Rules & Processes

**Version:** 1.0  
**Last Updated:** May 16, 2026  
**Language Support:** Arabic & English (Bilingual)

---

## Table of Contents

1. [System Overview](#system-overview)
2. [App 1: Accounts & User Management](#app-1-accounts--user-management)
3. [App 2: Employees Management](#app-2-employees-management)
4. [App 3: Departments & Job Titles](#app-3-departments--job-titles)
5. [App 4: Attendance & Punch Processing](#app-4-attendance--punch-processing)
6. [App 5: Timing Schedules](#app-5-timing-schedules)
7. [App 6: Leaves & Requests](#app-6-leaves--requests)
8. [App 7: Salaries](#app-7-salaries)
9. [App 8: Vehicles](#app-8-vehicles)
10. [Cross-App Workflows](#cross-app-workflows)

---

## System Overview

The HRMS (Human Resources Management System) is a comprehensive Django-based application designed for Saudi Arabia, supporting 3-4 users in a small office environment. The system manages:

- **Employee Information**: Saudi-specific fields including National ID, Iqamah, Passport, Medical Insurance, Driving License
- **Attendance Tracking**: Intelligent punch processing from biometric devices
- **Salary Calculations**: Automated salary processing with deductions and overtime
- **Leave Management**: Structured leave request and approval workflow
- **Department Organization**: Hierarchical department and job title structure
- **Vehicle Management**: Company fleet assignment and tracking

### Bilingual Support
All text fields support both Arabic and English:
- Department names: `name_en` + `name_ar`
- Employee names: `first_name_en`, `last_name_en`, `first_name_ar`, `last_name_ar`
- Job titles: `name_en` + `name_ar`
- Timing schedules: `name_en` + `name_ar`

### System Features
- **Timezone-Aware**: All timestamps use Django timezone settings (Saudi Arabia: Asia/Riyadh)
- **Database**: SQLite (default) or SQL Server
- **Authentication**: Custom User model linked to Employee records
- **Permissions**: Django groups and permissions system

---

## App 1: Accounts & User Management

### Purpose
Manages user authentication, account creation, and access control for the HRMS system.

### Data Model

```
User (Custom Django User)
├── username (unique)
├── email
├── password (hashed)
├── first_name
├── last_name
├── is_active (Boolean)
├── is_staff (Boolean)
├── is_superuser (Boolean)
├── employee (OneToOne FK → Employee, nullable)
├── phone (max 20 chars)
├── avatar (Image file)
├── preferred_language ('en' or 'ar')
├── groups (Many-to-Many → Django Groups)
└── user_permissions (Many-to-Many → Django Permissions)
```

### Business Rules

#### Rule 1.1: User-Employee Linking
- **Rule**: Each user account MAY be linked to exactly one Employee record
- **Effect**: One user can represent one employee, but not every user needs an employee record (e.g., admin-only accounts)
- **Example**: 
  - User "admin" → No Employee link (pure admin)
  - User "employee1" → Links to Employee record "EMP00001"

#### Rule 1.2: Superuser Privileges
- **Rule**: Superusers have all permissions without explicit assignment
- **Effect**: Superusers can access all sections including admin panel
- **Implementation**: Django's is_superuser flag

#### Rule 1.3: Language Preference
- **Rule**: Each user has a preferred_language setting (default: 'en')
- **Options**: 'en' (English) or 'ar' (Arabic)
- **Effect**: Controls UI language for that user session
- **Example**:
  - User "ali" prefers Arabic: `preferred_language = 'ar'`
  - User "sarah" prefers English: `preferred_language = 'en'`

#### Rule 1.4: Active Status
- **Rule**: Only active users (is_active = True) can login
- **Effect**: Deactivating a user prevents them from accessing the system
- **Use Case**: When an employee leaves or goes on extended leave

### Workflows

#### Workflow 1A: Create New User Account
```
1. Admin navigates to Admin Panel > Users
2. Clicks "Add User"
3. Enters username (must be unique)
4. Enters and confirms password
5. Sets is_staff = True (if needed for HR access)
6. Links to Employee record (optional)
7. Sets preferred_language
8. Assigns to groups (HR, Employees, Managers)
9. Saves → User account created
```

#### Workflow 1B: Configure User Permissions
```
1. Find user in admin panel
2. Click on user record
3. In "Groups" section, select appropriate groups:
   - HR Manager: Full access to all records
   - Department Manager: Access to department employees
   - Employee: Can view own records only
4. In "User Permissions" section, add specific permissions if needed
5. Save changes
```

#### Workflow 1C: Reset User Password
```
1. Admin navigates to Users
2. Clicks on user account
3. Changes password in password field
4. Saves
Note: Password is automatically hashed before storage
```

### Account Status Scenarios

| Scenario | is_active | is_staff | is_superuser | Access Level |
|----------|-----------|----------|--------------|--------------|
| Admin user | True | True | True | Full system access |
| HR Manager | True | True | False | All HR features via groups |
| Department Manager | True | True | False | Dept. employees via groups |
| Employee | True | False | False | Own records only |
| Inactive Employee | False | False | False | No access (locked) |

---

## App 2: Employees Management

### Purpose
Stores comprehensive employee information with Saudi Arabia-specific fields, tracking personal, financial, and document details.

### Data Model

```
Employee
├── Personal Information
│   ├── employee_id (auto-generated: EMP00001, EMP00002, etc.)
│   ├── employee_photo (Image, nullable)
│   ├── first_name_en, last_name_en
│   ├── first_name_ar, last_name_ar
│   ├── email
│   ├── contact_number
│   ├── relative_contact_number (emergency contact)
│   ├── gender ('male' / 'female')
│   ├── date_of_birth
│   └── iban (for salary transfer)
│
├── Nationality & ID Documents
│   ├── nationality ('saudi' / 'non_saudi')
│   ├── country (for non-Saudi: BD, EG, IN, JO, PK, PH, LK, SU, YE, OTHER)
│   ├── national_id (Saudi nationals, 10 digits)
│   ├── national_id_expiry (Date)
│   ├── iqamah_number (Non-Saudi, 12 digits)
│   ├── iqamah_expiry (Date)
│   ├── passport_number
│   └── passport_expiry (Date)
│
├── Medical & Driving Documents
│   ├── has_medical_insurance (Boolean)
│   ├── medical_insurance_number
│   ├── medical_insurance_expiry (Date)
│   ├── has_driving_licence (Boolean)
│   ├── driving_licence_type ('private' / 'heavytraffic')
│   └── driving_licence_expiry (Date)
│
├── Job Information
│   ├── department (FK → Department, nullable)
│   ├── job_title (FK → JobTitle, nullable)
│   ├── timing_schedule (FK → TimingSchedule, nullable)
│   └── joining_date
│
├── Financial Information
│   ├── basic_salary
│   ├── house_allowance
│   ├── transport_allowance
│   ├── other_allowances
│   └── total_salary (auto-calculated)
│
├── Benefits & Accommodation
│   ├── accommodation_type ('company' / 'private')
│   ├── has_company_vehicle (Boolean)
│   ├── vehicle (FK → Vehicle, nullable)
│   ├── vehicle_assignment_date
│
├── Status & Dates
│   ├── is_active (Boolean, default: True)
│   ├── created_at
│   └── updated_at
```

### Business Rules

#### Rule 2.1: Employee ID Auto-Generation
- **Rule**: Employee IDs are auto-generated in format `EMP00001`, `EMP00002`, etc.
- **Logic**: System takes last employee's ID number, increments by 1, pads to 5 digits
- **Example**:
  - Last employee: EMP00015
  - New employee: Auto-assigned EMP00016
- **Can Override**: Leave blank to auto-generate, or manually enter unique ID

#### Rule 2.2: Bilingual Name Fields
- **Rule**: All employee names must be entered in BOTH English and Arabic
- **Fields**: first_name_en, last_name_en, first_name_ar, last_name_ar
- **Effect**: Enables system-wide bilingual display
- **Validation**: Both fields are required

#### Rule 2.3: Nationality Determines Required Documents
- **For Saudi Nationals**:
  - national_id (10 digits): REQUIRED
  - national_id_expiry: REQUIRED
  - Iqamah fields: NOT needed
  - Passport: Optional
  
- **For Non-Saudi Nationals**:
  - iqamah_number (12 digits): REQUIRED
  - iqamah_expiry: REQUIRED
  - country: REQUIRED (dropdown list)
  - Passport: REQUIRED
  - passport_expiry: REQUIRED
  - national_id: NOT needed

#### Rule 2.4: Salary Components Auto-Calculation
- **Rule**: Total salary is auto-calculated
- **Formula**: `total_salary = basic_salary + house_allowance + transport_allowance + other_allowances`
- **Triggers**: Calculated automatically on save
- **Example**:
  ```
  basic_salary: 3000 SAR
  house_allowance: 500 SAR
  transport_allowance: 200 SAR
  other_allowances: 150 SAR
  total_salary: 3850 SAR (auto-calculated)
  ```

#### Rule 2.5: Vehicle Assignment Requires Driving License
- **Rule**: An employee can ONLY be assigned a vehicle if they have `has_driving_licence = True`
- **Effect**: System validates this before saving
- **Error Message**: "Employee must have a driving license to be assigned a vehicle"
- **Example**:
  ```
  INVALID: has_driving_licence = False, vehicle = Toyota
  VALID: has_driving_licence = True, vehicle = Toyota
  ```

#### Rule 2.6: Vehicle Availability Auto-Management
- **Rule**: When a vehicle is assigned to an employee, the vehicle's `is_available` flag changes to False
- **Logic**:
  - Assigning vehicle → `is_available` becomes False
  - Unassigning vehicle → `is_available` becomes True (released for others)
  - Changing vehicle assignment → Previous vehicle becomes available, new vehicle becomes unavailable
- **Example**:
  ```
  Initial: Vehicle "Toyota-123" is_available = True
  Action: Assign to Employee "EMP00001"
  Result: Vehicle is_available = False (now in use)
  
  Action: Reassign to Employee "EMP00002"
  Result: 
    - "Toyota-123" still is_available = False (new assignment)
    - If another vehicle was assigned to EMP00002, it becomes is_available = True
  ```

#### Rule 2.7: Department & Job Title Assignment
- **Rule**: Employees MAY be assigned to a department and job title (both optional)
- **Effect**: Used for organizational structure and leave approval routing
- **Workflow**:
  - Department manager (from Department record) receives leave requests
  - Job title used for reporting and organization
- **Example**:
  - Employee: "Ali Ahmed"
  - Department: "Finance" 
  - Job Title: "Accountant"
  - Department Manager: "Sarah Hassan"

#### Rule 2.8: Timing Schedule Assignment
- **Rule**: Each employee SHOULD be assigned a timing schedule
- **Effect**: Determines work hours, shifts, and grace periods for attendance
- **Impact**: Without timing schedule, employee cannot have valid attendance records
- **Example**:
  - Employee: "Mohammad Khan"
  - Timing Schedule: "Standard Schedule (8AM-12PM, 4PM-9PM)"

### Workflows

#### Workflow 2A: Create New Employee Record
```
1. Navigate to Employees section
2. Click "Add Employee"
3. Fill Personal Information:
   - First/Last name (English)
   - First/Last name (Arabic)
   - Email, Contact number
   - Gender, Date of birth
4. Select Nationality (Saudi / Non-Saudi)
5. Enter ID Documents based on nationality
6. Enter Medical Insurance & Driving License info
7. Select Department & Job Title
8. Select Timing Schedule
9. Enter Financial Information (Salary components)
10. Select Accommodation type
11. (Optional) Assign Company Vehicle
12. Save → Employee created with auto-generated ID
```

#### Workflow 2B: Update Employee Salary
```
1. Find employee in Employee List
2. Click on employee record
3. Scroll to "Financial Information" section
4. Update any salary component:
   - basic_salary
   - house_allowance
   - transport_allowance
   - other_allowances
5. Save → total_salary auto-updates
```

#### Workflow 2C: Assign Company Vehicle
```
1. Verify employee has: has_driving_licence = True
2. Edit employee record
3. Check: has_company_vehicle = True
4. Select vehicle from "vehicle" dropdown (shows only available vehicles)
5. Enter vehicle_assignment_date
6. Save → Vehicle marked as unavailable
```

#### Workflow 2D: Deactivate Employee (On Leave/Exit)
```
1. Find employee record
2. Edit
3. Uncheck: is_active checkbox
4. Save → Employee cannot login, appears in inactive list
```

#### Workflow 2E: Export Document Expiry Report
```
System tracks and alerts for expiring documents:
- National ID expiry
- Iqamah expiry
- Passport expiry
- Medical Insurance expiry
- Driving License expiry

Dashboard shows alerts for documents expiring within 30 days.
```

### Document Validation Rules

| Document | Saudi | Non-Saudi | Required? | Max Validity |
|----------|-------|-----------|-----------|--------------|
| National ID | Yes | No | Yes | Typically 10 years |
| Iqamah | No | Yes | Yes | 1-3 years |
| Passport | Optional | Yes | Yes | 5-10 years |
| Medical Insurance | Both | Both | Optional | 1-2 years |
| Driving License | Both | Both | If has_driving_licence=True | 5-10 years |

---

## App 3: Departments & Job Titles

### Purpose
Organizes employees into departments and defines job positions within those departments.

### Data Model

```
Department
├── name_en (unique per language)
├── name_ar (unique per language)
├── code (unique across system)
├── manager (employee ID or name string)
├── description
├── is_active (Boolean)
├── created_at
└── updated_at

JobTitle
├── name_en (unique per language)
├── name_ar (unique per language)
├── code (unique across system)
├── department (FK → Department, required)
├── description
├── is_active (Boolean)
├── created_at
└── updated_at
```

### Business Rules

#### Rule 3.1: Department Code Uniqueness
- **Rule**: Each department must have a unique code (e.g., DEPT-001, HR, FIN, etc.)
- **Effect**: Used for identification and reporting
- **Validation**: System prevents duplicate codes

#### Rule 3.2: Department Manager Assignment
- **Rule**: Department has a manager field (stored as string: employee ID or name)
- **Logic**: Manager field stores either employee_id (e.g., "EMP00001") or full name
- **Purpose**: Used for leave request approval routing
- **Example**:
  ```
  Department: Finance
  Manager: "EMP00005" (or "Ahmed Hassan")
  ```

#### Rule 3.3: Manager Display Resolution
- **Logic**: System attempts to resolve manager string to actual Employee:
  1. First: Try matching as employee_id (case-insensitive)
  2. Second: Try matching as full name (first + last name)
  3. If found: Display employee's full_name
  4. If not found: Display the raw string
- **Example**:
  ```
  Manager field: "EMP00005"
  System resolves to: Employee with ID EMP00005
  Display: "Ali Mohammed" (full_name of that employee)
  ```

#### Rule 3.4: Job Title Must Belong to Department
- **Rule**: Each job title is assigned to exactly one department
- **Effect**: Cannot have orphaned job titles without departments
- **Cascade**: Deleting department cascades to delete all its job titles
- **Example**:
  ```
  Department: Finance
    └── Senior Accountant (JobTitle)
    └── Junior Accountant (JobTitle)
    └── Finance Manager (JobTitle)
  ```

#### Rule 3.5: Code Fields Must Be Unique
- **Rule**: Both department codes and job title codes must be unique across system
- **Validation**: System prevents duplicates
- **Purpose**: For data import and external system integration

#### Rule 3.6: Bilingual Names
- **Rule**: Department and job titles have both English and Arabic names
- **Fields**: name_en (English), name_ar (Arabic)
- **Display**: UI shows appropriate language based on user's language setting

#### Rule 3.7: Active Status for Reporting
- **Rule**: Inactive departments/job titles (is_active=False) don't appear in dropdown selections
- **Effect**: Prevents assigning employees to inactive positions
- **Usage**: Mark as inactive instead of deleting for historical records

### Workflows

#### Workflow 3A: Create Department
```
1. Navigate to Departments section
2. Click "Add Department"
3. Enter:
   - name_en (e.g., "Finance")
   - name_ar (e.g., "المالية")
   - code (unique: DEPT-001, FIN, etc.)
   - manager (employee ID or name, optional)
   - description (optional)
4. Check: is_active = True
5. Save → Department created
```

#### Workflow 3B: Create Job Titles Under Department
```
1. Navigate to Job Titles section
2. Click "Add Job Title"
3. Enter:
   - name_en (e.g., "Senior Accountant")
   - name_ar (e.g., "محاسب أول")
   - code (unique: JOB-001, ACC-SR, etc.)
   - Select department
   - description (optional)
4. Check: is_active = True
5. Save → Job Title created
```

#### Workflow 3C: Deactivate Department
```
1. Find department in Department List
2. Click to edit
3. Uncheck: is_active
4. Save → Inactive (all job titles under it become unavailable too)
```

#### Workflow 3D: Update Department Manager
```
1. Find department
2. Click to edit
3. In "manager" field, enter:
   - Option A: Employee ID (e.g., "EMP00005")
   - Option B: Full name (e.g., "Ali Mohammed")
4. Save → Manager updated
5. System will resolve to actual employee for display
```

### Department-JobTitle Hierarchy Example

```
Company Structure:
├── Finance Department (manager: EMP00001 - Ahmed Hassan)
│   ├── Finance Manager
│   ├── Senior Accountant
│   └── Junior Accountant
│
├── HR Department (manager: EMP00002 - Fatima Khan)
│   ├── HR Manager
│   ├── Recruitment Specialist
│   └── Payroll Officer
│
└── Operations (manager: EMP00003 - Mohammed Ali)
    ├── Operations Manager
    ├── Supervisor
    └── Coordinator
```

---

## App 4: Attendance & Punch Processing

### Purpose
Processes biometric punch data to create accurate attendance records with intelligent check-in/check-out determination.

### Core Concept: Intelligent Punch Processing

The system processes raw punch records through three stages:

```
Stage 1: RAW PUNCHES (from biometric device)
  └─ Multiple punches per day: 8:05, 8:10, 8:15, 11:50, 12:05, 12:08, etc.

Stage 2: NORMALIZATION
  └─ Group punches into IN/OUT sequence, handle device errors

Stage 3: INTELLIGENT PAIRING (Core Algorithm)
  └─ Determine which punches are check-in vs check-out using:
     • Closest-to-boundary logic
     • Shift time windows
     • Grace period rules
     • Multiple shift detection
```

### Data Models

```
RawAttendancePunch (imported from device)
├── employee_id (string, not FK)
├── punch_time (datetime, timezone-aware)
├── flag_1 / flag_2 / flag_3 / flag_4 (device flags)

AttendancePunch (normalized)
├── employee (FK → Employee)
├── punch_time (datetime, normalized local time)
├── punch_type ('IN' or 'OUT')

Attendance (processed & calculated)
├── employee (FK → Employee)
├── timing_schedule (FK → TimingSchedule)
├── date
├── status ('present', 'absent', 'weekend', 'half_day', 'holiday', 'leave')
├── check_in_first, check_out_first (TimeField)
├── check_in_second, check_out_second (TimeField)
├── late_minutes_first, late_minutes_second
├── early_leave_minutes_first, early_leave_minutes_second
├── missing_in_first, missing_out_first (Boolean)
├── missing_in_second, missing_out_second (Boolean)
├── overtime_hours (Decimal)
├── total_work_hours (Float)
└── notes (manual verification flags)
```

### Business Rules - Attendance Status Determination

#### Rule 4.1: Weekend Detection
- **Rule**: If the work date falls on a non-working day per timing schedule, status = 'weekend'
- **Example**:
  - Timing Schedule: Saturday-Thursday (5 days)
  - Friday: status = 'weekend'
  - No punches needed, no late minutes

#### Rule 4.2: Holiday Detection
- **Rule**: If a holiday event covers the date and applies to the employee, status = 'holiday'
- **Example**:
  - Holiday: "Eid Al-Fitr" (3 days: May 1-3)
  - Employee on May 1: status = 'holiday'
  - No attendance checking required

#### Rule 4.3: Full Day Present
- **Rule**: If employee has check-in AND check-out for ALL required shifts, status = 'present'
- **Logic**:
  - One shift schedule: Needs check_in_first + check_out_first
  - Two shift schedule: Needs all 4 (check_in_first + check_out_first + check_in_second + check_out_second)
- **Example - One Shift**:
  ```
  Schedule: 8:00 AM - 12:00 PM (one shift only)
  Punches: 8:05 AM, 11:55 AM
  Result: status = 'present' ✓
  ```

- **Example - Two Shifts**:
  ```
  Schedule: 8:00-12:00, 4:00-9:00 PM
  Punches: 8:05, 11:50, 4:02, 8:45
  Result: status = 'present' ✓
  ```

#### Rule 4.4: Half Day
- **Rule**: If employee has check-in/check-out for SOME (but not all) required shifts, status = 'half_day'
- **Example**:
  ```
  Schedule: 8:00-12:00, 4:00-9:00 PM
  Punches: 8:05, 11:50 (only first shift, no second shift)
  Result: status = 'half_day' (worked half the day)
  ```

#### Rule 4.5: Absent
- **Rule**: If no punches exist on a working day (not weekend/holiday), status = 'absent'
- **Example**:
  ```
  Date: Monday (working day)
  Schedule: 8:00 AM - 12:00 PM
  Punches: None
  Result: status = 'absent'
  ```

### Business Rules - Punch Processing Algorithm

#### Rule 4.6: Intelligent Check-In/Check-Out Detection

**The Core Algorithm:**

```
For each shift:
1. Find all punches within the shift time window
   (window = shift time ± 2 hours for buffer)
   
2. If NO punches: Missing punch, mark as missing_in / missing_out

3. If ONE punch: 
   - Record as check-in
   - Mark as "requiring manual verification"
   - Flag in notes: "[Manual verification required: single punch detected]"
   
4. If MULTIPLE punches (2+ punches):
   a) Select check-in: Punch closest to shift START time
   b) Select check-out: Punch closest to shift END time (after check-in)
   c) Ignore all other punches
```

**Why This Works:**
- Employee typically punches close to actual start time
- Check-in should be earliest punch close to scheduled start
- Check-out should be last punch close to scheduled end
- Accidental double-punches are automatically filtered

#### Rule 4.7: Grace Period Application

- **Rule**: Grace period (default 15 minutes) applies ONLY to check-in time
- **Logic**:
  ```
  If (check_in_time - scheduled_start_time) ≤ grace_period:
    late_minutes = 0
  Else:
    late_minutes = (check_in_time - scheduled_start_time) - grace_period
  ```

- **Examples**:
  ```
  Schedule: 8:00 AM, Grace Period: 15 minutes
  
  Punch 8:05 AM:
    Difference: 5 minutes
    Late Minutes: 0 (within grace) ✓
  
  Punch 8:15 AM:
    Difference: 15 minutes
    Late Minutes: 0 (exactly at grace limit) ✓
  
  Punch 8:20 AM:
    Difference: 20 minutes
    Late Minutes: 5 (20 - 15) ✓
  
  Punch 8:30 AM:
    Difference: 30 minutes
    Late Minutes: 15 (30 - 15) ✓
  ```

#### Rule 4.8: Early Leave Calculation

- **Rule**: If check-out is BEFORE scheduled end time, calculate early leave
- **Logic**:
  ```
  If check_out_time < scheduled_end_time:
    early_leave_minutes = scheduled_end_time - check_out_time
  Else:
    early_leave_minutes = 0
  ```

- **Examples**:
  ```
  Schedule End: 12:00 PM
  
  Check-out 12:00 PM:
    Early Minutes: 0 ✓
  
  Check-out 11:50 AM:
    Early Minutes: 10 ✓
  
  Check-out 11:30 AM:
    Early Minutes: 30 ✓
  ```

#### Rule 4.9: Missing Punch Flags

- **Rule**: System tracks which punches are missing using boolean flags
- **Flags**: 
  - missing_in_first (no check-in for first shift)
  - missing_out_first (no check-out for first shift)
  - missing_in_second (no check-in for second shift)
  - missing_out_second (no check-out for second shift)

- **Logic**: Set to True if no punch found in shift window
- **Use**: For admin review and troubleshooting

#### Rule 4.10: Overtime Calculation

- **Rule**: Calculate overtime hours ONLY if worked hours > scheduled hours
- **Logic**:
  ```
  scheduled_hours = total hours from timing schedule
  worked_hours = (check_out - check_in) for each shift, summed
  
  If worked_hours > scheduled_hours:
    overtime_hours = worked_hours - scheduled_hours
  Else:
    overtime_hours = 0
  ```

- **Examples**:
  ```
  Schedule: 
    Shift 1: 8:00-12:00 (4 hours)
    Shift 2: 4:00-9:00 PM (5 hours)
    Total: 9 hours
  
  Actual Work:
    Shift 1: 8:05-12:05 (4 hours)
    Shift 2: 4:00-9:30 PM (5.5 hours)
    Total: 9.5 hours
  
  Overtime: 0.5 hours ✓
  ```

### Data Import Process

#### Workflow 4A: Import Raw Punch Data

```
1. Prepare .dat file from biometric device
   Format: EMPLOYEE_ID YYYY-MM-DD HH:MM:SS [FLAGS...]
   
   Example:
   EMP00001 2026-05-15 08:05:30 1 0 0 0
   EMP00001 2026-05-15 12:05:45 0 0 0 0
   EMP00002 2026-05-15 08:02:15 1 0 0 0
   
2. Navigate to Attendance > Import Attendance
3. Select .dat file
4. Click "Import"
5. System processes:
   a) Creates RawAttendancePunch records
   b) Normalizes to AttendancePunch (IN/OUT alternation)
   c) Processes each employee-date to create Attendance records
   d) Shows warnings for:
      - Employees without timing schedule
      - Single punch records (manual verification needed)
   
6. Review warnings
7. Confirm import
```

### Attendance Processing Workflow

#### Workflow 4B: Process Daily Attendance

```
System automatically processes after each punch import:

For each (employee, date) combination:

1. Retrieve all punches for that day
2. Get employee's timing_schedule
3. Check if date is weekend or holiday
4. If weekend: status = 'weekend', skip punch processing
5. If holiday: status = 'holiday', skip punch processing
6. If working day:
   a) Identify shift windows (first + second shift if exists)
   b) For first shift:
      - Find all punches in first shift window
      - Apply intelligent check-in/check-out detection
      - Calculate late minutes using grace period
      - Calculate early leave minutes
      - Calculate worked hours
   c) For second shift (if exists):
      - Repeat step b for second shift
   d) Calculate total worked hours and overtime
   e) Determine final status (present / half_day / absent)
   f) Set missing punch flags where applicable
7. Create/update Attendance record
```

### Manual Verification Process

#### Workflow 4C: Review & Verify Flagged Records

```
1. View attendance records with missing data:
   - Filter by: missing_in_first, missing_out_first, etc.
   - Or search for notes containing "[Manual verification required]"

2. For each flagged record:
   a) Review the situation (e.g., single punch)
   b) Option A: Confirm automatic determination
   c) Option B: Manually adjust check-in/check-out times
   d) Option C: Mark employee as absent
   e) Save changes

3. Once verified, remove the flag note
```

### Attendance Summary Report

#### Workflow 4D: Generate Attendance Summary

```
1. Select date range: from_date to to_date
2. Select employee
3. System generates report showing:
   
   Daily Records (in date range):
   - Date | Status | Check-in-1 | Check-out-1 | Late | Early | Check-in-2 | Check-out-2
   
   Totals Summary:
   - Present days: X
   - Half days: X
   - Absent: X
   - Leave: X
   - Holiday/Weekend: X
   - Total late minutes: X
   - Total early leave minutes: X
   - Total overtime hours: X
   - Total worked hours: X
   - Missing punches: X
   
4. Can export to print or PDF
```

### Leave Impact on Attendance

#### Rule 4.11: Approved Leave Status Override
- **Rule**: If an approved Leave record covers a date, status becomes 'leave' regardless of punches
- **Logic**: 
  ```
  If Attendance.date within approved Leave.start_date to Leave.end_date:
    Attendance.status = 'leave'
  ```
- **Example**:
  ```
  Employee takes approved leave: May 15-17
  May 15: status = 'leave' (even if punched)
  May 16: status = 'leave' (even if absent)
  May 17: status = 'leave' (even if no punches)
  ```

### Weekend-Absence Adjustment

#### Rule 4.12: Weekend Within Absence Streak
- **Rule**: If 7+ consecutive days include weekends within an absence streak, weekends convert to 'absent'
- **Purpose**: Distinguishes between normal weekends and extended unpaid absences
- **Logic**:
  ```
  For each consecutive segment of (absent + weekend):
    If segment_length ≥ 7 days:
      Convert all 'weekend' in segment to 'absent'
  ```
- **Example**:
  ```
  May 10 (Thu): absent
  May 11 (Fri): weekend
  May 12 (Sat): weekend
  May 13 (Sun): weekend
  May 14 (Mon): absent
  May 15 (Tue): absent
  May 16 (Wed): absent
  May 17 (Thu): absent
  
  Result: 8-day stretch (≥7), so:
  May 11, 12, 13 change from 'weekend' to 'absent'
  ```

---

## App 5: Timing Schedules

### Purpose
Defines work hours, shifts, and break schedules for employees.

### Data Model

```
TimingSchedule
├── name_en (unique)
├── name_ar (unique)
├── description
├── working_days (comma-separated: '0,1,2,3,4' for Mon-Fri)
├── first_check_in (TimeField)
├── first_check_out (TimeField)
├── second_check_in (TimeField, nullable)
├── second_check_out (TimeField, nullable)
├── grace_period_minutes (default: 15)
├── is_active (Boolean)
├── created_at
└── updated_at

Working Days Map:
0 = Monday
1 = Tuesday
2 = Wednesday
3 = Thursday
4 = Friday
5 = Saturday
6 = Sunday
```

### Business Rules

#### Rule 5.1: Working Days Configuration
- **Rule**: Working days are stored as comma-separated string of day numbers
- **Example**:
  ```
  '0,1,2,3,4' = Monday-Friday (Standard)
  '5,6,0,1,2,3' = Saturday-Wednesday (Saudi standard)
  '5,6,0,1,2,3,4' = Saturday-Friday (6 days)
  ```

- **No Working Day**: If no second shift, Friday (4) is weekend

#### Rule 5.2: Single vs. Dual Shift Schedules
- **Rule**: Timing schedule can have either 1 or 2 shifts
- **One Shift**: Only first_check_in + first_check_out (second shift fields empty)
- **Two Shifts**: All four times filled

- **Example - One Shift**:
  ```
  Name: "Standard 8-4"
  first_check_in: 08:00
  first_check_out: 16:00
  second_check_in: NULL
  second_check_out: NULL
  Total Hours: 8
  ```

- **Example - Two Shifts**:
  ```
  Name: "Split Schedule"
  first_check_in: 08:00
  first_check_out: 12:00
  second_check_in: 16:00
  second_check_out: 21:00
  Total Hours: 9
  ```

#### Rule 5.3: Grace Period
- **Rule**: Grace period applies to check-in times (not check-out)
- **Default**: 15 minutes
- **Customizable**: Can be set per timing schedule
- **Effect**: Lateness waived if within grace period

#### Rule 5.4: Total Work Hours Calculation
- **Rule**: System calculates total work hours from shift times
- **Logic**:
  ```
  For each shift:
    hours = (check_out_time - check_in_time)
    if end_time < start_time: add 24 hours (overnight shift)
  
  total_work_hours = sum of all shifts
  ```

- **Example**:
  ```
  Shift 1: 8:00 - 12:00 = 4 hours
  Shift 2: 16:00 - 21:00 = 5 hours
  Total: 9 hours
  ```

#### Rule 5.5: Overnight Shift Handling
- **Rule**: If shift crosses midnight (end_time < start_time), add 24 hours
- **Example - Night Shift**:
  ```
  first_check_in: 22:00
  first_check_out: 06:00 (next day)
  Calculated: 22:00 to 06:00 + 24 hours = 8 hours
  ```

#### Rule 5.6: Break Duration Auto-Calculation
- **Rule**: If two shifts exist, break = time between first_check_out and second_check_in
- **Formula**:
  ```
  break_duration = second_check_in - first_check_out
  ```

- **Example**:
  ```
  first_check_out: 12:00
  second_check_in: 16:00
  break_duration: 4 hours
  ```

### Workflows

#### Workflow 5A: Create Timing Schedule
```
1. Navigate to Attendance > Timing Schedules
2. Click "Add Timing Schedule"
3. Enter:
   - name_en (e.g., "Standard Schedule")
   - name_ar (e.g., "الجدول القياسي")
   - description
4. Set working_days:
   - Select: Saturday, Sunday, Monday, Tuesday, Wednesday, Thursday
   - (exclude Friday for Saudi standard)
5. Set Shift 1:
   - first_check_in: 8:00 AM
   - first_check_out: 12:00 PM
6. Set Shift 2 (optional):
   - second_check_in: 4:00 PM
   - second_check_out: 9:00 PM
7. Set grace_period_minutes (default: 15)
8. Check: is_active = True
9. Save → Schedule created
10. System auto-calculates total work hours
```

#### Workflow 5B: View Schedule Details
```
When viewing a timing schedule:
- System displays:
  • Working days (formatted: "Saturday, Sunday, Monday...")
  • Total work hours (e.g., "9h 0m")
  • Break duration (if two shifts)
  • Grace period
```

---

## App 6: Leaves & Requests

### Purpose
Manages leave requests, approvals, and tracking of employee absences and special requests.

### Data Model

```
Leave (aka Request)
├── employee (FK → Employee)
├── leave_type (choice field)
│   ├── 'annual': Annual leave
│   ├── 'sick': Sick leave
│   ├── 'emergency': Emergency leave
│   ├── 'maternity': Maternity leave (women)
│   ├── 'paternity': Paternity leave (men)
│   ├── 'hajj': Hajj/pilgrimage leave
│   └── 'iternity': Itinerary request (travel)
│
├── start_date (DateField)
├── end_date (DateField)
├── duration (auto-calculated, in days)
├── reason (TextField)
├── status (choice field)
│   ├── 'pending': Awaiting approval
│   ├── 'approved': Approved
│   └── 'rejected': Rejected
│
├── substitute (FK → Employee, optional)
├── paid_leave (Boolean)
├── itinerary (Boolean, marks itinerary requests)
├── first_approval (string: approver name/ID)
├── final_approval (FK → Employee)
├── applied_on (DateTime, auto-set)
├── approved_on (DateTime, auto-set on approval)
├── attachment (File upload, optional)
└── (relations for tracking)
```

### Business Rules

#### Rule 6.1: Leave Request Submission
- **Rule**: Employee submits leave request through the system
- **Required Fields**: employee, leave_type, start_date, end_date
- **Optional Fields**: reason, substitute, attachment
- **Default Status**: 'pending' (awaiting approval)

#### Rule 6.2: Duration Auto-Calculation
- **Rule**: Leave duration is auto-calculated in days (inclusive)
- **Formula**: `duration = (end_date - start_date) + 1`
- **Example**:
  ```
  start_date: May 15
  end_date: May 17
  duration: 3 days (inclusive of both dates)
  ```

#### Rule 6.3: Date Validation
- **Rule**: end_date must be >= start_date
- **Validation**: System prevents saving if end_date < start_date
- **Error**: "End date must be on or after the start date"

#### Rule 6.4: First Approval Auto-Assignment
- **Rule**: First approval is auto-set to the employee's department manager
- **Logic**: Retrieves department.manager from employee's department
- **Effect**: Department manager is automatically notified
- **Example**:
  ```
  Employee: Ali Mohammed (Department: Finance)
  Department Finance Manager: Ahmed Hassan (EMP00005)
  Auto-set first_approval: "Ahmed Hassan" / "EMP00005"
  ```

#### Rule 6.5: Leave Type Classifications

| Type | Code | Paid? | Requires Reason? | Notes |
|------|------|-------|------------------|-------|
| Annual Leave | annual | Yes | Optional | Employees are entitled to annual leave |
| Sick Leave | sick | Optional | Yes | Medical certificate may be required |
| Emergency Leave | emergency | Optional | Yes | Sudden urgent situations |
| Maternity Leave | maternity | Yes | No | Women only, statutory right |
| Paternity Leave | paternity | Yes | No | Men only, for newborn |
| Hajj Leave | hajj | Optional | No | For pilgrimage, typically unpaid |
| Itinerary Request | iternity | No | Yes | Special request format (itinerary=True) |

#### Rule 6.6: Substitute Employee Assignment
- **Rule**: Employee can optionally assign a substitute to cover their duties
- **Effect**: Substitute employee is notified of coverage
- **Example**:
  ```
  Employee: Fatima Khan (Finance)
  Leave: May 15-20
  Substitute: Layla Ahmed (Finance)
  Note: Layla handles Fatima's duties during leave
  ```

#### Rule 6.7: Paid vs. Unpaid Leave
- **Rule**: paid_leave flag determines salary impact
- **Paid Leave**: Employee receives full salary during leave
- **Unpaid Leave**: Salary deductions apply (configured in Salary app)
- **Effect**: Used by payroll system for calculations

#### Rule 6.8: Leave Approval Workflow
- **Status Progression**:
  ```
  pending → approved (or rejected)
  ```
- **Approver**: Final approval by HR or manager
- **Effect**: Once approved, affects attendance status (see Rule 4.11)

#### Rule 6.9: Attachment Upload
- **Rule**: Optional attachment for documentation (e.g., medical certificate)
- **Upload Path**: leaves/attachments/
- **Use Case**: Sick leave with medical certificate

### Workflows

#### Workflow 6A: Submit Leave Request
```
1. Employee navigates to Leaves/Requests section
2. Clicks "Request Leave"
3. Selects leave_type from dropdown
4. Enters start_date and end_date
5. (Optional) Selects substitute employee
6. (Optional) Enters reason
7. (Optional) Uploads attachment
8. Checks paid_leave if applicable
9. Submits → Request created with status='pending'
10. System auto-sets:
    - duration (calculated)
    - first_approval (department manager)
    - applied_on (current datetime)
```

#### Workflow 6B: Approve Leave Request
```
1. HR/Manager navigates to Leaves section
2. Sees pending requests (status='pending')
3. Clicks on a request to review
4. Reviews:
   - Employee name
   - Leave type and dates
   - Reason and attachment (if any)
   - Department manager approval
5. Option A: Click "Approve"
   - Status changes to 'approved'
   - final_approval set to approver
   - approved_on set to current datetime
6. Option B: Click "Reject"
   - Status changes to 'rejected'
   - Include rejection reason
```

#### Workflow 6C: View Leave Impact on Attendance
```
Once leave is approved:
1. Generate Attendance Summary for leave period
2. Dates in leave range show:
   - Status: 'leave' (regardless of punches)
   - No late/early deductions
   - Not counted in absences
```

#### Workflow 6D: Itinerary Request (Special)
```
For travel/business trip requests:
1. Create Leave request
2. Set leave_type: 'itinery'
3. Auto-sets itinerary=True
4. Usually unpaid (paid_leave=False)
5. Approval process same as other leaves
6. Creates attendance record with status='leave'
```

---

## App 7: Salaries

### Purpose
Calculates, tracks, and manages employee salaries with components, deductions, and overtime.

### Data Model

```
Salary
├── employee (FK → Employee)
├── from_date (DateField)
├── to_date (DateField)
├── (Unique together: employee + from_date + to_date)
│
├── Income Components
│   ├── basic_salary
│   ├── house_allowance
│   ├── transport_allowance
│   ├── other_allowances
│   └── (Total of above = gross_salary_components)
│
├── Overtime
│   ├── overtime_hours (Decimal)
│   ├── overtime_rate (hourly rate)
│   └── overtime_amount (auto-calculated: hours × rate)
│
├── Deductions
│   ├── deductions (other deductions)
│   ├── late_deductions (for late arrivals)
│   ├── absent_deductions (for absences)
│   ├── half_day_deductions (for half days)
│   └── early_leave_deductions (for early departures)
│
├── Calculated Fields
│   ├── gross_salary (auto-calculated)
│   ├── net_salary (auto-calculated)
│
├── Payment Status
│   ├── is_paid (Boolean)
│   ├── payment_date (DateField)
│   └── notes (TextField)
│
└── (created_at, updated_at)
```

### Business Rules

#### Rule 7.1: Salary Period Uniqueness
- **Rule**: Only one salary record per employee per date range
- **Constraint**: Unique together (employee, from_date, to_date)
- **Effect**: Prevents duplicate salary records for same period
- **Example**:
  ```
  Valid:
    Employee Ali: May 1-31
    Employee Ali: June 1-30
  
  Invalid:
    Employee Ali: May 1-31 (duplicate - error!)
  ```

#### Rule 7.2: Gross Salary Calculation
- **Rule**: Gross salary includes all income components + overtime
- **Formula**:
  ```
  gross_salary = (
    basic_salary +
    house_allowance +
    transport_allowance +
    other_allowances +
    overtime_amount
  )
  ```

- **Example**:
  ```
  basic_salary: 3,000 SAR
  house_allowance: 500 SAR
  transport_allowance: 200 SAR
  other_allowances: 150 SAR
  overtime_amount: 300 SAR
  ───────────────
  gross_salary: 4,150 SAR
  ```

#### Rule 7.3: Total Deductions Calculation
- **Rule**: Sum of all deduction categories
- **Formula**:
  ```
  total_deductions = (
    deductions +
    late_deductions +
    absent_deductions +
    half_day_deductions +
    early_leave_deductions
  )
  ```

- **Example**:
  ```
  deductions (other): 200 SAR
  late_deductions: 50 SAR
  absent_deductions: 500 SAR (2 days × 250)
  half_day_deductions: 125 SAR (1 half day)
  early_leave_deductions: 100 SAR
  ───────────────
  total_deductions: 975 SAR
  ```

#### Rule 7.4: Net Salary Calculation
- **Rule**: Net salary = gross salary - total deductions
- **Formula**:
  ```
  net_salary = gross_salary - total_deductions
  ```

- **Example**:
  ```
  gross_salary: 4,150 SAR
  total_deductions: 975 SAR
  ───────────────
  net_salary: 3,175 SAR
  ```

#### Rule 7.5: Overtime Amount Calculation
- **Rule**: Overtime amount = overtime_hours × overtime_rate
- **Formula**:
  ```
  overtime_amount = overtime_hours × overtime_rate
  ```

- **Example**:
  ```
  overtime_hours: 10
  overtime_rate: 30 SAR/hour
  overtime_amount: 300 SAR
  ```

#### Rule 7.6: Deduction Categories

| Deduction Type | Calculation | Purpose |
|---|---|---|
| late_deductions | Generated by payroll based on late minutes | Penalty for lateness |
| absent_deductions | Generated by payroll based on absent days | Penalty for absence |
| half_day_deductions | Generated by payroll based on half days | Reduced compensation |
| early_leave_deductions | Generated by payroll based on early leave | Penalty for early departures |
| deductions | Manual entry | Other deductions (loans, fines, etc.) |

#### Rule 7.7: Payment Status Tracking
- **Rule**: Track whether salary is paid and payment date
- **Fields**:
  - is_paid: Boolean flag
  - payment_date: Date when payment was made
- **Example**:
  ```
  May salary:
    is_paid: True
    payment_date: 2026-06-05 (paid on June 5)
  ```

#### Rule 7.8: Salary Auto-Calculation on Save
- **Rule**: When salary record is saved, calculations are auto-performed
- **Triggers**:
  ```
  1. gross_salary calculated from components
  2. total_deductions summed
  3. net_salary calculated
  4. All fields updated before saving
  ```

### Workflows

#### Workflow 7A: Create Salary Record
```
1. Navigate to Salaries section
2. Click "Add Salary"
3. Select employee
4. Set period: from_date to to_date
5. Enter income components:
   - basic_salary (from employee record)
   - house_allowance
   - transport_allowance
   - other_allowances
6. Enter overtime:
   - overtime_hours
   - overtime_rate
7. Enter deductions (if any):
   - late_deductions
   - absent_deductions
   - half_day_deductions
   - early_leave_deductions
   - deductions (other)
8. Save → Record created
9. System auto-calculates:
   - overtime_amount
   - gross_salary
   - total_deductions
   - net_salary
```

#### Workflow 7B: Auto-Generate Monthly Salaries from Attendance
```
HR System may auto-generate salary records based on attendance:

1. At end of month, system processes:
   For each active employee:
     a) Get attendance records for the month
     b) Count: absent days, half days, late minutes, early leave minutes
     c) Calculate deductions based on configured rates
     d) Create Salary record with:
        - Salary components from employee record
        - Calculated deductions
        - Overtime from attendance

2. Deduction rate configuration (example):
   - Late penalty: 2 SAR per minute late
   - Absent penalty: 200 SAR per day
   - Half day penalty: 100 SAR per half day
   - Early leave penalty: 5 SAR per minute

3. Generate Salary > Manual Review > Approve
```

#### Workflow 7C: Mark Salary as Paid
```
1. Find salary record
2. Click to edit
3. Check: is_paid = True
4. Set payment_date (today)
5. Save → Salary marked as paid
```

#### Workflow 7D: Generate Salary Report
```
1. Select date range: from_date to to_date
2. Select employee(s)
3. Generate report showing:
   - Employee name + ID
   - Salary period
   - Gross salary breakdown
   - Deductions breakdown
   - Net salary
   - Payment status
4. Export to PDF or print
```

### Salary Calculation Examples

#### Example 1: Basic Employee
```
Employee: Ahmed Hassan
Period: May 1-31, 2026

Income Components:
  basic_salary: 3,000 SAR
  house_allowance: 500 SAR
  transport_allowance: 200 SAR
  other_allowances: 150 SAR
  ═════════════════════════
  Subtotal: 3,850 SAR

Overtime:
  overtime_hours: 5
  overtime_rate: 40 SAR/hour
  overtime_amount: 200 SAR

gross_salary = 3,850 + 200 = 4,050 SAR

Deductions:
  late_deductions: 30 SAR (3 days × 10)
  absent_deductions: 400 SAR (2 days × 200)
  half_day_deductions: 0 SAR
  early_leave_deductions: 50 SAR
  deductions (other): 0 SAR
  ═════════════════════════
  total_deductions: 480 SAR

net_salary = 4,050 - 480 = 3,570 SAR
```

#### Example 2: Employee with Special Circumstances
```
Employee: Fatima Khan
Period: May 1-31, 2026

Income Components:
  basic_salary: 4,000 SAR
  house_allowance: 800 SAR
  transport_allowance: 300 SAR
  other_allowances: 200 SAR
  ═════════════════════════
  Subtotal: 5,300 SAR

Overtime:
  overtime_hours: 0 (no overtime)
  overtime_amount: 0 SAR

gross_salary = 5,300 SAR

Deductions:
  Sick leave: 1 day → 1,000 SAR
  Half days: 2 → 500 SAR
  Late: 20 minutes → 40 SAR
  ═════════════════════════
  total_deductions: 1,540 SAR

net_salary = 5,300 - 1,540 = 3,760 SAR
```

---

## App 8: Vehicles

### Purpose
Manages company vehicle fleet, assignments to employees, and document tracking (insurance, inspection, registration).

### Data Model

```
Vehicle
├── Identification
│   ├── owner_id_number (owner's national ID)
│   ├── plate_number (unique)
│   ├── sequence_number (unique, registration number)
│
├── Vehicle Details
│   ├── maker (choice: Toyota, Honda, Nissan, etc.)
│   ├── model (e.g., "Camry", "Civic")
│   ├── vehicle_type (choice: Sedan, SUV, Pickup, Van, Truck, Bus, Other)
│   ├── color
│
├── Document Tracking
│   ├── insurance_expiry (Date)
│   ├── inspection_expiry (Date)
│   ├── registration_expiry (Date)
│
├── Status & Assignment
│   ├── is_available (Boolean, auto-managed)
│   ├── assigned_employees (reverse relation)
│
├── Additional Info
│   ├── notes (TextField)
│   ├── created_at
│   └── updated_at
```

### Business Rules

#### Rule 8.1: Plate Number Uniqueness
- **Rule**: Each vehicle must have a unique plate number
- **Validation**: System prevents duplicate plate numbers
- **Purpose**: Unique identification on roads

#### Rule 8.2: Sequence Number Uniqueness
- **Rule**: Each vehicle must have a unique sequence number (registration)
- **Validation**: System prevents duplicates
- **Purpose**: Registration/insurance identification

#### Rule 8.3: Maker & Model Selection
- **Rule**: Maker is a predefined list of manufacturers
- **Options**: Toyota, Honda, Nissan, Hyundai, Kia, Ford, Chevrolet, Mitsubishi, Mercedes, Other
- **Model**: Free text field for specific model name
- **Example**:
  ```
  Maker: Toyota
  Model: Camry 2024
  ```

#### Rule 8.4: Vehicle Type Classification
- **Rule**: Vehicle type categorizes the vehicle
- **Options**: Sedan, SUV, Pickup, Van, Truck, Bus, Other
- **Purpose**: Used for assignments and fleet management
- **Example**:
  ```
  Type: SUV (suitable for company executives)
  Type: Pickup (suitable for operations/logistics)
  ```

#### Rule 8.5: Availability Flag Auto-Management
- **Rule**: Vehicle's is_available flag is automatically managed based on employee assignments
- **Logic**:
  - No assignment: is_available = True
  - Assigned to employee: is_available = False
  - Assignment removed: is_available = True
- **Automatic**: No manual intervention needed

#### Rule 8.6: Assigned Employee Query
- **Rule**: System can retrieve the assigned employee for a vehicle
- **Relation**: Many vehicles can exist, but max 1 employee per vehicle at a time
- **Property**: assigned_employee returns first (and only) assigned employee
- **Example**:
  ```
  vehicle.assigned_employee → Employee object (or None)
  ```

#### Rule 8.7: Status Label Generation
- **Rule**: Vehicle status label is generated dynamically
- **Logic**:
  ```
  If is_available = True:
    status = "Available"
  Else if is_available = False:
    status = assigned_employee.get_assignment_label()
    (e.g., "Assigned to Ali Mohammed - Finance Department")
  ```

#### Rule 8.8: Document Expiry Tracking
- **Rule**: System tracks expiry dates for three key documents
- **Documents**:
  - insurance_expiry: Vehicle insurance validity
  - inspection_expiry: Annual technical inspection
  - registration_expiry: Vehicle registration
- **Purpose**: Alerts for upcoming expirations
- **Dashboard Alert**: Shows vehicles with documents expiring within 30 days

#### Rule 8.9: Assignment Requirements
- **Rule**: Employee must have has_driving_licence=True to be assigned a vehicle
- **Validation**: Checked when assigning during employee edit
- **Error**: "Employee must have a driving license to be assigned a vehicle"

#### Rule 8.10: Vehicle-Employee Relationship
- **Rule**: One vehicle can be assigned to at most one employee
- **One-to-Many (inverse)**: One employee can have at most one vehicle
- **Implementation**: Foreign key in Employee model points to Vehicle
- **Lifecycle**:
  ```
  1. Create vehicle → is_available = True
  2. Assign to employee → is_available = False
  3. Unassign from employee → is_available = True
  4. Reassign to different employee → stays False, updates assignment
  ```

### Workflows

#### Workflow 8A: Add New Vehicle
```
1. Navigate to Vehicles section
2. Click "Add Vehicle"
3. Enter vehicle information:
   - owner_id_number (owner's national ID)
   - plate_number (unique: e.g., "جزعم 123")
   - sequence_number (registration: e.g., "3456789")
4. Select:
   - maker (e.g., Toyota)
   - vehicle_type (e.g., SUV)
5. Enter:
   - model (e.g., "Prado 2024")
   - color (e.g., "Silver")
6. Set expiry dates:
   - insurance_expiry
   - inspection_expiry
   - registration_expiry
7. Add notes (optional)
8. Save → Vehicle created with is_available = True
```

#### Workflow 8B: Assign Vehicle to Employee
```
1. Edit employee record
2. Check: has_driving_licence = True (required)
3. Check: has_company_vehicle = True
4. Select vehicle from dropdown (shows only available vehicles)
5. Set vehicle_assignment_date
6. Save → Vehicle marked as unavailable
```

#### Workflow 8C: Unassign Vehicle from Employee
```
1. Edit employee record
2. Uncheck: has_company_vehicle = False
3. Clear vehicle selection (set to None)
4. Save → Vehicle marked as available
```

#### Workflow 8D: Monitor Document Expiry
```
1. View Vehicles list
2. Dashboard highlights vehicles with:
   - insurance_expiry within 30 days
   - inspection_expiry within 30 days
   - registration_expiry within 30 days
3. Click on vehicle to renew documents
4. Update expiry dates
5. Save → Alert cleared
```

#### Workflow 8E: View Vehicle Assignment Status
```
Vehicle Detail View Shows:
- Plate number
- Owner ID
- Maker, Model, Type, Color
- Current assignment status:
  • "Available" (if not assigned)
  • "Assigned to Ali Mohammed - Finance Dept" (if assigned)
- Document expiry dates
- Assignment history (if tracked)
```

---

## Cross-App Workflows

### Workflow A: End-to-End Employee Onboarding

```
Step 1: Create Employee Record (Employees App)
├─ Fill personal information (bilingual names)
├─ Enter nationality & document details
├─ Assign to Department & Job Title
├─ Assign Timing Schedule
└─ Enter Salary Components

Step 2: Create User Account (Accounts App)
├─ Create user with unique username
├─ Link to Employee record
├─ Assign to groups (e.g., "Employees")
└─ Set preferred language

Step 3: Configure Access (Accounts App)
├─ Assign user groups/permissions
├─ Set is_staff if needed
└─ Save

Step 4: First Attendance Record (Attendance App)
├─ System auto-creates attendance records based on timing schedule
├─ Employee ready to punch in biometric device

Result: New employee fully configured and ready to work
```

### Workflow B: Monthly Salary Processing

```
Step 1: Attendance Collection (Attendance App)
├─ Import punch data from biometric devices
├─ System processes all punches into attendance records
├─ Generates: check-in, check-out, late minutes, early leave, overtime

Step 2: Leave Processing (Leaves App)
├─ Approve pending leave requests
├─ System updates attendance status to 'leave' for those dates
└─ Leave impacts salary calculations

Step 3: Generate Salary Records (Salaries App)
├─ For each employee, create salary record for the month
├─ Calculate deductions based on:
│  ├─ Attendance: absent days, half days, late minutes
│  ├─ Overtime: from attendance records
│  └─ Leaves: paid/unpaid determination
├─ Add any manual adjustments
└─ Calculate gross & net salary

Step 4: Approve & Pay (Salaries App)
├─ Review salary records
├─ Mark as_paid = True
├─ Record payment_date
└─ Generate bank transfer file or receipts

Result: All employees paid accurately based on attendance and leaves
```

### Workflow C: Employee with Vehicle Assignment

```
Step 1: Employee Setup (Employees App)
├─ Create employee record
├─ Verify: has_driving_licence = True
├─ Verify: driving_licence_expiry is valid (not expired)
└─ Save

Step 2: Vehicle Management (Vehicles App)
├─ Add vehicle to fleet
├─ Initially: is_available = True
└─ Save

Step 3: Assign Vehicle (Employees App)
├─ Edit employee record
├─ Check: has_driving_licence = True (auto-verified by system)
├─ Set: has_company_vehicle = True
├─ Select vehicle from dropdown
├─ Set: vehicle_assignment_date
├─ Save → Triggers update:
│  ├─ Employee.vehicle = selected vehicle
│  └─ Vehicle.is_available = False
└─ Save

Step 4: Ongoing Management
├─ Dashboard monitors vehicle documents
├─ Alerts for expiring insurance/inspection/registration
├─ If employee leaves:
│  ├─ Unassign vehicle from employee
│  └─ Vehicle.is_available = True (available for reassignment)

Result: Vehicle properly assigned and tracked for compliance
```

### Workflow D: Leave Request with Substitute

```
Step 1: Submit Leave Request (Leaves App)
├─ Employee selects dates
├─ Selects leave_type (e.g., 'annual')
├─ Optionally selects substitute employee
├─ Provides reason & attachment
└─ Submits

Step 2: Auto-Assignment (Leaves App)
├─ System auto-assigns to department manager for first_approval
└─ Request status = 'pending'

Step 3: Department Manager Review
├─ Sees pending request
├─ Reviews leave details
├─ Approves or rejects

Step 4: Attendance Impact (Attendance App)
├─ Once approved, dates show status = 'leave'
├─ No late/early deductions
├─ Not counted as absence
└─ Substitute employee may see coverage notes

Step 5: Salary Impact (Salaries App)
├─ Paid leave: Salary deduction = 0
├─ Unpaid leave: Salary deduction = daily rate × days
└─ Reflected in monthly salary calculation

Result: Leave processed, attendance updated, salary calculated
```

### Workflow E: Department Manager Reviews Team Attendance

```
Step 1: Access Department Dashboard
├─ Manager logs in as user with "Department Manager" group

Step 2: View Team Attendance Summary
├─ Filter by date range
├─ View all employees in department
├─ See: Present, Absent, Late, Early Leave, Overtime

Step 3: Review Flagged Records
├─ Filter for "requires manual verification" records
├─ For each flagged record:
│  ├─ Review punch details
│  ├─ Confirm, adjust, or reject
│  └─ Add notes

Step 4: Action Items
├─ Address high absenteeism
├─ Approve overtime compensation
├─ Flag serious attendance issues for HR

Result: Department-level oversight of team attendance
```

---

## Summary: Key System Principles

### 1. **Bilingual Throughout**
- All user-facing data supports Arabic & English
- User preference controls interface language
- System auto-translates based on selection

### 2. **Automatic Calculations**
- Employee salary components → total_salary (auto-calculated)
- Attendance punches → check-in/out (intelligent algorithm)
- Salary components + deductions → net salary (auto-calculated)
- Vehicle assignments → availability flag (auto-updated)

### 3. **Document-Centric**
- Tracking expiry dates for all employee documents (ID, Iqamah, Passport, Insurance, Driving License)
- Vehicle documents (Insurance, Inspection, Registration)
- System alerts for upcoming expirations

### 4. **Approval Workflows**
- Leave requests → Department Manager → HR approval
- Attendance verification → Manual review for flagged records
- Salary approval before payment

### 5. **Saudi Arabia Specific**
- Support for both Saudi nationals (National ID) and expatriates (Iqamah, Passport)
- Multiple shift schedules common in Saudi work culture
- Weekend configurations (Saturday-Thursday working days)
- Religious holiday considerations

### 6. **Multi-User for Small Office**
- Suitable for 3-4 users
- Role-based access (Admin, HR Manager, Department Manager, Employee)
- Department-level data visibility
- Employee self-service for leave requests

### 7. **Compliance & Audit Trail**
- All changes tracked (created_at, updated_at)
- Attendance verification for audit purposes
- Salary history maintained
- Leave approval trail

---

## Document History

| Version | Date | Changes |
|---------|------|---------|
| 1.0 | May 16, 2026 | Initial complete system documentation |

---

**For questions or system improvements, refer to the specific app documentation or contact system administrator.**
