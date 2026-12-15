# BriefReady

### Turn Unclear Client Requests into Clear, Actionable Project Briefs

BriefReady is an AI-powered project requirement analysis platform designed to bridge the communication gap between clients and developers.

It transforms unstructured client requests into structured project briefs, identifies missing or unclear requirements, generates relevant clarification questions, and helps teams align with clients before starting development.

---

## Key Features

### 1. AI-Powered Requirement Analysis
- Converts unstructured client requests into structured project briefs.
- Identifies confirmed, unclear, and missing requirements.
- Generates relevant clarification questions.
- Provides evidence-based requirement analysis.

### 2. Client Collaboration
- Generates shareable client forms.
- Allows clients to clarify project requirements.
- Updates project briefs based on client responses.
- Supports requirement tracking throughout the process.

### 3. Visual Preview
- Generates visual previews based on project requirements.
- Supports different design themes and color palettes.
- Allows clients to approve designs or request changes.

### 4. Project Management
- User authentication with login and signup.
- Individual project dashboard.
- Project details and requirement tracking.
- Project readiness scoring.

### 5. Export Options
- Download project briefs as PDF.
- Export structured briefs in Markdown format.

### 6. Reliability and Performance
- PostgreSQL database integration.
- Database connection pooling.
- Input validation and error handling.
- API optimization and frontend code splitting.

---

## Technology Stack

| Component | Technologies |
|---|---|
| Frontend | React, JavaScript, CSS |
| Build Tool | Vite |
| Backend | Python, Flask |
| Database | PostgreSQL |
| AI Integration | Google Gemini API |
| Database Driver | Psycopg 3 |
| PDF Generation | ReportLab |
| API Security | Flask-CORS, Flask-Limiter |
| Production Server | Gunicorn |
| Version Control | Git and GitHub |

---

## Project Architecture

BriefReady follows a frontend-backend architecture.

1. The React frontend collects project information from users.
2. The Flask backend processes requests and communicates with the Gemini API.
3. The AI analyzes project requirements and generates structured results.
4. PostgreSQL stores user accounts, projects, requirements, and feedback.
5. Clients interact through shareable forms.
6. Updated requirements are reflected in project briefs and exports.

---

## Project Structure

```text
BriefReady/
│
├── backend/
│   ├── app.py
│   ├── database.py
│   └── requirements.txt
│
├── frontend/
│   ├── src/
│   ├── public/
│   ├── package.json
│   └── index.html
│
├── .gitignore
└── README.md
```

---

## Getting Started

### Prerequisites

- Python 3.10 or later
- Node.js and npm
- PostgreSQL
- Google Gemini API key

### 1. Clone the Repository

```bash
git clone https://github.com/jyotisethi578-afk/BriefReady.git
cd BriefReady
```

### 2. Backend Setup

Create and activate a Python virtual environment.

```bash
python -m venv venv
```

Install the dependencies.

```bash
pip install -r backend/requirements.txt
```

### 3. Configure Environment Variables

Create a `.env` file in the project root.

```env
GEMINI_API_KEY=your_gemini_api_key
FLASK_SECRET_KEY=your_secret_key
DATABASE_URL=your_postgresql_connection_string
APP_ENV=development
DEMO_EMAIL=your_demo_email
DEMO_PASSWORD=your_demo_password
FRONTEND_URL=http://localhost:5173
```

The demo account variables are optional.

Never commit API keys, passwords, or database credentials to GitHub.

### 4. Start the Backend

From the project root, run:

```bash
python -m backend.app
```

The backend will run at:

```text
http://localhost:5055
```

### 5. Frontend Setup

Open another terminal.

```bash
cd frontend
npm install
```

Create a `.env` file inside the frontend directory.

```env
VITE_API_BASE_URL=http://localhost:5055
```

Start the frontend:

```bash
npm run dev
```

The frontend will be available at:

```text
http://localhost:5173
```

---

## Environment Variables

| Variable | Description |
|---|---|
| `GEMINI_API_KEY` | Google Gemini API authentication |
| `FLASK_SECRET_KEY` | Flask session security |
| `DATABASE_URL` | PostgreSQL connection string |
| `APP_ENV` | Application environment |
| `FRONTEND_URL` | Allowed frontend origin |
| `DEMO_EMAIL` | Optional demo account email |
| `DEMO_PASSWORD` | Optional demo account password |
| `VITE_API_BASE_URL` | Frontend API base URL |

---

## Future Scope

- Advanced AI-based requirement analysis.
- Improved client-developer collaboration.
- More flexible visual preview customization.
- Additional export formats.
- Enhanced project planning and workflow automation.

---

## Project Objective

BriefReady aims to reduce misunderstandings between clients and developers by making project requirements clearer, more structured, and easier to validate before development begins.

---

## License

This project is developed as a hackathon project.