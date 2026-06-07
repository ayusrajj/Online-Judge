# ⚡ Online Judge System

<div align="center">
  <img src="static/screenshots/logo.png" alt="Logo" width="200"/>
  <h3>A Mini LeetCode & Codeforces hybrid — a competitive programming platform with an automated local C++ execution engine.</h3>
</div>

---

## ✨ Features
- **Online Compiler & Playground**: Write, test, and run your code directly in the browser.
- **SDE Sheet & DSA Patterns**: Track your progress against curated lists of top technical interview questions.
- **Company-Wise Filtering**: Prepare for interviews with company-specific problem lists and interactive progress bars.
- **Multiplayer Battles**: Race against friends in real-time to solve coding problems!
- **True Competitive Programming Engine**: Code is compiled and executed in a secure, local C++ judge engine that checks runtime and memory constraints against strict test cases.

---

## 📸 Screenshots

### Dashboard
![Dashboard](static/screenshots/home.png)

### Problems Library
![Problems](static/screenshots/problems.png)

### The Playground Compiler
![Playground](static/screenshots/playground.png)

### DSA Patterns
![DSA Patterns](static/screenshots/dsa_patterns.png)

### Company Wise Preparation
![Company Wise](static/screenshots/company_wise.png)

### Company Specific Problems
![Company Detail](static/screenshots/company_detail.png)

### 1v1 Battle Arena
![Battle Arena](static/screenshots/battle.png)

### User Profile & Analytics
![User Profile](static/screenshots/profile.png)

---

## 🚀 Quick Start (Docker)

If you have Docker installed, you can spin up the entire application (Flask backend, MySQL database, and C++ judge engine) with a single command:

```bash
docker-compose up --build
```

The application will be accessible at `http://localhost:5001`.

## 💻 Local Setup (Without Docker)

If you prefer to run the application directly on your host machine:

### 1. Database Setup
Create a MySQL database and import the schema:
```bash
mysql -u root -p -e "CREATE DATABASE online_judge;"
mysql -u root -p online_judge < schema.sql
```

### 2. Compile the Judge Engine
The platform requires the C++ judge engine to be compiled on your machine:
```bash
cd judge_engine
make
cd ..
```

### 3. Install Dependencies & Run
Set up a Python virtual environment, install the dependencies, and start the Flask server:
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Start the application
python3 app.py
```

The application will be accessible at `http://localhost:5001`.

## 🛠️ Tech Stack
- **Backend**: Python, Flask
- **Database**: MySQL
- **Judge Engine**: Native C++ with UNIX process isolation
- **Frontend**: HTML5, CSS3, JavaScript (No heavy frameworks, just pure speed!)

---
<div align="center">
  <i>Developed by Ayush Raj (IIT Guwahati)</i>
</div>
