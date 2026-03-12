# Placement Portal Application

A comprehensive web application designed for institutes to manage campus recruitment activities involving companies, students, and placement drives.

## Project Overview

The Placement Portal streamlines the recruitment process, replacing manual spreadsheet tracking with a unified platform for three distinct user roles:

1.  **Admin (Institute Placement Cell):** Manages the entire ecosystem, approving companies and placement drives, and overseeing all registered students and companies.
2.  **Company:** Registers, creates placement drives (job postings), reviews student applications, and manages candidate statuses (Shortlisted, Selected, Rejected).
3.  **Student:** Self-registers, views approved placement opportunities, applies for jobs, and tracks their application history.

## Technology Stack

*   **Backend:** Python 3, Flask
*   **Database:** SQLite (managed via Flask-SQLAlchemy)
*   **Authentication:** Flask-Login, Werkzeug (for password hashing)
*   **Frontend:** HTML5, CSS3 (Custom Professional Light Theme), Bootstrap 5, Jinja2 Templating

## Setup Instructions

Follow these steps to run the application locally:

### 1. Prerequisites
Ensure you have Python 3 installed on your system.

### 2. Installation
Navigate to the project directory and install the required dependencies:

```bash
pip install -r requirements.txt
```

### 3. Database Initialization
The application is configured to automatically create the SQLite database (`placement.db`) and the default Admin user on its first run.

### 4. Running the Application
Start the Flask development server:

```bash
python app.py
```

The application will be accessible at `http://127.0.0.1:5000/`.

## Default Access Credentials

Upon the initial run, a default Super Admin account is automatically generated:

*   **Username:** `admin`
*   **Password:** `admin`

*(Note: It is highly recommended to change this password in a production environment, although this project is intended for local demonstration purposes).*

## Application Flow

1.  **Companies** must register and then wait for an **Admin** to approve their account before they can log in.
2.  Once approved, a **Company** can create a "Placement Drive" (job posting).
3.  The **Admin** must then approve the Placement Drive before it becomes visible to students.
4.  **Students** can register freely, log in, and apply to any *Approved* placement drives.
5.  **Companies** can then view the applicants for their drives and update their status.
