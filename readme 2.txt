1️⃣ Prerequisites

Python 3.11+

PostgreSQL

Docker (for Trivy scans)

PowerShell or terminal

2️⃣ Project Structure
container-vuln-scanner/
├─ api/
│  ├─ main.py        # API application
│  ├─ worker.py      # Background worker
│  └─ database.py    # DB models and session
├─ venv/             # Python virtual environment
└─ README.md


Ignore __MACOSX folders if present (created by macOS ZIP).

3️⃣ Setup Instructions 
Step 1: Extract & Navigate (in vscode terminal)
cd path\to\container-vuln-scanner

Step 2: Create Virtual Environment
python -m venv venv
.\venv\Scripts\Activate.ps1

Step 3(PostgreSQL): Setup PostgreSQL Database

Create a database and user:

CREATE DATABASE vuln_scanner_db;
CREATE USER scanner_user WITH PASSWORD '1234';
GRANT ALL PRIVILEGES ON DATABASE vuln_scanner_db TO scanner_user;


Ensure the connection string in database.py matches:

SQLALCHEMY_DATABASE_URL = "postgresql://scanner_user:1234@localhost:5432/scanner_db"


Step 4: Initialize Database (in vscode terminal):

The tables are automatically created when running the API:

cd api
python -m uvicorn main:app --reload

4️⃣ Running the API

Starts at: http://127.0.0.1:8000/

Swagger docs: http://127.0.0.1:8000/docs

Endpoints:

POST /scan?image_name=IMAGE → Queue a new scan

GET /history → View all scan results

5️⃣ Running the Worker (in vscode terminal):

In another terminal (with venv activated):

cd api
python worker.py


Worker will:

Poll for pending scans in the DB

Run Trivy scans via Docker

Update DB with vulnerability counts and status="completed"

Make sure Docker is running.

