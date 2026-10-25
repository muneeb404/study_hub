# StudyHub Backend Guide

This document explains how to install, run, test, and use the StudyHub backend API.
The backend is a Django REST Framework application with JWT authentication and a
role-based learning-management workflow.

## 1. Backend technology

- Python
- Django
- Django REST Framework
- Simple JWT
- SQLite by default for local development
- PostgreSQL-compatible configuration for deployment

The Django project is in `backend/`.

## 2. Project structure

```text
backend/
|-- manage.py
|-- requirements.txt
|-- .env
|-- studyhub/
|   |-- settings.py       # Django and database configuration
|   |-- urls.py           # /api/ and /api/auth/ entry points
|   |-- asgi.py
|   `-- wsgi.py
|-- accounts/
|   |-- serializers.py    # registration and user response formats
|   |-- views.py          # registration, login support, logout, user management
|   `-- urls.py
`-- core/
    |-- models.py         # users' profiles and learning data
    |-- serializers.py
    |-- permissions.py    # role and ownership rules
    |-- views.py          # API viewsets and dashboard
    |-- urls.py
    `-- tests.py
```

## 3. Installation

Open PowerShell at the repository root:

```powershell
cd D:\study_hub\backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

If PowerShell blocks activation, use the Python executable directly:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## 4. Configuration

The settings load `backend/.env` automatically. Supabase is selected when all five
database values are present. The current repository `.env` uses these lowercase
names:

```text
host=your-supabase-host
port=5432
database=postgres
user=your-supabase-user
password=your-supabase-password
```

The settings also accept uppercase deployment-style names:

```text
DJANGO_SECRET_KEY=replace-with-a-long-random-secret
DJANGO_DEBUG=False
DJANGO_ALLOWED_HOSTS=example.com,www.example.com
DB_ENGINE=django.db.backends.postgresql
DB_NAME=studyhub
DB_USER=studyhub_user
DB_PASSWORD=replace-with-database-password
DB_HOST=your-postgres-host
DB_PORT=5432
```

Set these variables in the hosting provider's secret/environment settings. Do not
commit real passwords, production secret keys, or private database URLs.

When all Supabase values are present, Django uses PostgreSQL with
`sslmode=require`. If one or more values are missing, Django falls back to local
SQLite so configuration checks and unit tests can still run. For a real Supabase
run, ensure the password is present in `.env` or the hosting provider's secrets.
Before deployment, always provide a real `DJANGO_SECRET_KEY`, set
`DJANGO_DEBUG=False`, and configure `DJANGO_ALLOWED_HOSTS`.

## 5. Database setup

Run migrations before starting the server:

```powershell
cd D:\study_hub\backend
python manage.py migrate
```

Create an administrator for the Django admin site if needed:

```powershell
python manage.py createsuperuser
```

The API administrator role is stored in `UserProfile.role`. A superuser is treated
as an API administrator automatically. For a normal user, assign the role through
the database or the admin API after an administrator exists.

## 6. Running the backend

```powershell
cd D:\study_hub\backend
python manage.py runserver
```

The development server is normally available at:

```text
http://127.0.0.1:8000/
```

The Django admin site is:

```text
http://127.0.0.1:8000/admin/
```

## 7. Authentication

The API uses Bearer JWT authentication. Login returns an access token and a
refresh token:

```http
POST /api/auth/login/
Content-Type: application/json

{
  "username": "student",
  "password": "StrongPass123!"
}
```

Use the access token on protected requests:

```http
Authorization: Bearer <access-token>
```

Refresh an expired access token:

```http
POST /api/auth/token/refresh/
Content-Type: application/json

{
  "refresh": "<refresh-token>"
}
```

Logout blacklists the refresh token:

```http
POST /api/auth/logout/
Authorization: Bearer <access-token>
Content-Type: application/json

{
  "refresh": "<refresh-token>"
}
```

After logout, the refresh token cannot be used again.

## 8. Authentication endpoints

| Method | Endpoint | Authentication | Purpose |
|---|---|---|---|
| `POST` | `/api/auth/register/` | Public | Register a student account |
| `POST` | `/api/auth/login/` | Public | Obtain access and refresh tokens |
| `POST` | `/api/auth/token/refresh/` | Public with refresh token | Obtain a new access token |
| `POST` | `/api/auth/logout/` | Required | Blacklist a refresh token |
| `GET` | `/api/auth/me/` | Required | Get the current user's profile |
| `GET` | `/api/auth/users/` | Admin only | List users |
| `GET` | `/api/auth/users/{id}/` | Admin only | View one user |
| `PATCH` | `/api/auth/users/{id}/` | Admin only | Update user details or role |
| `DELETE` | `/api/auth/users/{id}/` | Admin only | Delete a user |

Registration always creates a `student`. It does not accept a role field, which
prevents a new user from registering as an instructor or administrator.

## 9. Core API endpoints

All core endpoints require authentication.

| Resource | List/create | Detail/update/delete |
|---|---|---|
| Courses | `/api/courses/` | `/api/courses/{id}/` |
| Enrollments | `/api/enrollments/` | `/api/enrollments/{id}/` |
| Lessons | `/api/lessons/` | `/api/lessons/{id}/` |
| Assignments | `/api/assignments/` | `/api/assignments/{id}/` |
| Submissions | `/api/submissions/` | `/api/submissions/{id}/` |
| Dashboard | `GET /api/dashboard/` | Not applicable |

The API is generated by DRF routers, so list endpoints also support trailing
slashes as shown above.

## 10. Typical workflow

### 10.1 Register a student

```powershell
$body = @{
    username = "student1"
    email = "student1@example.com"
    password = "StrongPass123!"
} | ConvertTo-Json

Invoke-RestMethod `
    -Method Post `
    -Uri http://127.0.0.1:8000/api/auth/register/ `
    -ContentType "application/json" `
    -Body $body
```

### 10.2 Login

```powershell
$login = @{
    username = "student1"
    password = "StrongPass123!"
} | ConvertTo-Json

$tokens = Invoke-RestMethod `
    -Method Post `
    -Uri http://127.0.0.1:8000/api/auth/login/ `
    -ContentType "application/json" `
    -Body $login

$headers = @{
    Authorization = "Bearer $($tokens.access)"
}
```

### 10.3 Browse available courses

```powershell
Invoke-RestMethod `
    -Method Get `
    -Uri http://127.0.0.1:8000/api/courses/ `
    -Headers $headers
```

Students see available courses only. Instructors see their own courses. Admins
see all courses.

### 10.4 Enroll in a course

```powershell
$enrollment = @{ course = 1 } | ConvertTo-Json

Invoke-RestMethod `
    -Method Post `
    -Uri http://127.0.0.1:8000/api/enrollments/ `
    -Headers $headers `
    -ContentType "application/json" `
    -Body $enrollment
```

The database has a unique constraint on `(student, course)`, and the API returns
`400 Bad Request` for a duplicate enrollment.

### 10.5 Instructor creates a course

```json
{
  "title": "Django REST API",
  "description": "Build a secure backend API.",
  "category": "Programming",
  "is_available": true
}
```

Send this payload to `POST /api/courses/` with an instructor token. The current
authenticated instructor is assigned automatically; clients cannot choose another
user as the course owner.

### 10.6 Instructor creates a lesson

```json
{
  "course": 1,
  "title": "Authentication",
  "description": "JWT authentication fundamentals."
}
```

Send to `POST /api/lessons/`. The instructor must own the course.

### 10.7 Instructor creates an assignment

```json
{
  "lesson": 1,
  "title": "Build a login endpoint",
  "description": "Implement the endpoint.",
  "instructions": "Return access and refresh tokens.",
  "deadline": "2026-12-31T23:59:59Z"
}
```

Send to `POST /api/assignments/`. The instructor must own the lesson's course.

### 10.8 Student submits work

```json
{
  "assignment": 1,
  "submitted_text": "My solution is included here."
}
```

Send to `POST /api/submissions/`. The student must be enrolled in the assignment's
course, and the deadline must not have passed. A second submission updates the
student's existing submission instead of creating a duplicate.

### 10.9 Instructor grades a submission

```json
{
  "grade": "95.00",
  "feedback": "Good work. Add more validation next time."
}
```

Send to `PATCH /api/submissions/{id}/` with the instructor's token. Instructors
can only see and grade submissions for their own courses.

## 11. Role permissions

### Student

- Register, login, logout, and view their own profile
- Browse available courses
- Enroll in courses
- View only their enrollments
- View lessons and assignments only for enrolled courses
- Submit and update their own work before the deadline
- View only their own submissions and grades
- Cannot create or manage courses, lessons, or assignments
- Cannot grade submissions

### Instructor

- Create courses owned by the authenticated instructor
- List, edit, and delete only their own courses
- Create and manage lessons in their courses
- Create and manage assignments in their courses
- View enrolled students in their courses
- View and grade submissions in their courses
- Cannot access another instructor's private course data

### Administrator

- View and manage all users
- Change user roles
- View and manage all courses and learning data
- View the global dashboard

## 12. Dashboard responses

`GET /api/dashboard/` returns role-specific data:

- Student: role, enrollments, and personal submissions
- Instructor: role, owned courses, enrollment count, and submission count
- Administrator: user, course, enrollment, and submission totals

## 13. Data model

```text
User
`-- UserProfile (role: admin, instructor, or student)

User (instructor) 1 ---- * Course
User (student)    1 ---- * Enrollment * ---- 1 Course
Course            1 ---- * Lesson
Lesson            1 ---- * Assignment
User (student)    1 ---- * Submission * ---- 1 Assignment
```

Important integrity rules:

- One profile per user
- One enrollment per student/course pair
- One submission per student/assignment pair
- Course ownership is checked on every write
- Student access to learning material requires enrollment

## 14. Testing and validation

Run all backend tests:

```powershell
cd D:\study_hub\backend
python manage.py test accounts core -v 1
```

Run Django configuration checks:

```powershell
python manage.py check
```

Check whether migrations are missing:

```powershell
python manage.py makemigrations --check --dry-run
```

Compile all Python files:

```powershell
$files = Get-ChildItem -Recurse -File -Filter *.py | ForEach-Object { $_.FullName }
python -m py_compile $files
```

The current automated suite covers:

- Registration and login
- Refresh-token logout and blacklisting
- Instructor lesson and assignment creation
- Student material visibility
- Course ownership restrictions
- Duplicate enrollment rejection
- Private submissions
- Instructor grading

## 15. Common errors

### `401 Unauthorized`

The access token is missing, expired, malformed, or sent without the `Bearer`
prefix. Login again or refresh the access token.

### `403 Forbidden`

The user is authenticated but does not have the required role or does not own the
requested course. Changing an ID in the URL cannot bypass queryset filtering.

### `400 Duplicate enrollment`

The student is already enrolled. Use the existing enrollment rather than posting
the same course again.

### `400 Deadline has passed`

Submissions are rejected after the assignment deadline. Update the deadline as an
instructor if the course policy allows it.

### Database connection failure

For local development, remove database environment variables or configure SQLite.
For PostgreSQL, verify `DB_ENGINE`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`,
and `DB_PORT`.

### `No module named django`

Activate the virtual environment and install dependencies:

```powershell
python -m pip install -r requirements.txt
```

## 16. Production checklist

Before deployment:

1. Set a strong, private `DJANGO_SECRET_KEY`.
2. Set `DJANGO_DEBUG=False`.
3. Set exact production `DJANGO_ALLOWED_HOSTS`.
4. Configure PostgreSQL environment variables.
5. Run `python manage.py migrate`.
6. Run `python manage.py check --deploy`.
7. Run the complete test suite.
8. Serve with a production WSGI/ASGI server rather than `runserver`.
9. Configure HTTPS and secure proxy headers at the hosting layer.
10. Configure CORS only for the trusted frontend origins if a separate frontend is used.
11. Back up the production database.
12. Never commit `.env`, database passwords, JWT secrets, or generated databases.

## 17. Backend status

The backend has been checked with:

- Django system checks: passing
- Migration consistency check: passing
- Python compilation: passing
- Automated API tests: passing
