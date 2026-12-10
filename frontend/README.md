# BriefReady

**Turn vague client requests into clear, structured, and review-ready project briefs.**

BriefReady is an AI-powered project briefing tool designed for freelancers and small teams. It helps identify missing requirements, clarify client expectations, generate structured project briefs, and create visual website previews for client review.

## Problem Statement

Freelancers and small teams often receive incomplete project requests through chats or emails. Important details such as pages, features, design preferences, content, and deadlines may be missing or unclear.

BriefReady helps reduce misunderstandings by organizing client requirements before project development begins.

## Key Features

- **AI Requirement Analysis:** Extracts confirmed, unclear, and missing project requirements from client requests.
- **Evidence-Based Analysis:** Connects extracted requirements with relevant quotes from the original client request.
- **Readiness Assessment:** Identifies missing information and generates a project readiness score.
- **Client Clarification:** Generates prioritized questions that clients can answer through a shareable link.
- **Updated Project Brief:** Generates a structured brief using the original request and client responses.
- **Editable Brief:** Allows users to review, edit, save, and finalize project requirements.
- **Visual Website Preview:** Creates a visual website concept based on finalized project requirements.
- **Client Review:** Allows clients to approve the preview or request changes with feedback.
- **PDF Export:** Exports the project brief and relevant preview information into a PDF document.
- **Project Workspace:** Allows users to view and manage their projects.

## Technology Stack

### Frontend
- React.js
- Vite
- JavaScript
- HTML and CSS
- React Router
- html2canvas

### Backend
- Python
- Flask
- Gemini API
- SQLite
- ReportLab

## Application Workflow

1. User creates a project and enters the client's original request.
2. Gemini AI analyzes the request and identifies confirmed, unclear, and missing information.
3. BriefReady validates extracted evidence against the original request.
4. The system generates clarification questions.
5. The client opens a shareable link and submits answers.
6. AI generates an updated project brief.
7. The user reviews, edits, and finalizes the brief.
8. BriefReady generates a visual website preview.
9. The client reviews the preview and approves it or requests changes.
10. The project information can be exported as a PDF.

## Project Structure

```text
BriefReady/
│
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── Workspace.jsx
│   │   ├── NewProject.jsx
│   │   ├── Analysis.jsx
│   │   ├── ClientForm.jsx
│   │   ├── ProjectDetails.jsx
│   │   ├── PreviewPage.jsx
│   │   └── main.jsx
│   └── package.json
│
├── backend/
│   ├── app.py
│   ├── database.py
│   └── .env
│
├── .gitignore
└── README.md
```

## Installation and Setup

### Prerequisites
- Python
- Node.js and npm
- Gemini API key

### 1. Clone the Repository

```bash
git clone <your-repository-link>
cd BriefReady
```

### 2. Backend Setup

```bash
cd backend
python -m venv venv
```

Activate the virtual environment.

**Windows PowerShell:**

```powershell
.\venv\Scripts\Activate.ps1
```

Install the required Python packages:

```bash
pip install flask flask-cors google-genai python-dotenv reportlab
```

Create a `.env` file inside the backend folder and add your Gemini API key using the environment variable name expected by `app.py`.

Initialize the database:

```bash
python database.py
```

Start the backend:

```bash
python app.py
```

### 3. Frontend Setup

Open another terminal:

```bash
cd frontend
npm install
npm install react-router-dom html2canvas
npm run dev
```

Open the local frontend URL displayed in the terminal.

## Responsible AI and Validation

BriefReady is designed to reduce incorrect assumptions during project planning.

- Extracted requirements are checked against the original client request.
- Unsupported details should not be treated as confirmed requirements.
- Missing information remains pending clarification.
- Clients can review the generated preview before approval.
- Human review is maintained before finalizing the project brief.

## Current Scope and Limitations

BriefReady currently focuses on requirement analysis, clarification, structured briefs, visual website previews, client review, and PDF export.

The visual preview is a design concept and does not represent a fully developed, production-ready website. Features such as actual payment processing, live e-commerce functionality, and project execution tracking are outside the current scope.

## Future Scope

- Improved AI-generated website layouts and design customization.
- More flexible visual preview components.
- Enhanced project version history.
- Additional export formats.
- Improved authentication and access control.

## Team

**Team Name:** Yujo

Built for HackWithPune.