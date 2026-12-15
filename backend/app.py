from flask import Flask, jsonify, request, send_file, session
from werkzeug.security import generate_password_hash, check_password_hash
from flask_cors import CORS
import os
import json
import re
import base64
import psycopg
import secrets
import time

from datetime import datetime, timezone
from dotenv import load_dotenv
from google import genai

from backend.vague_terms import VAGUE_TERMS
from backend.database import init_db, get_db_connection

from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from reportlab.platypus import Table, TableStyle

from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    KeepTogether,
    Spacer,
    Table,
    TableStyle,
    PageBreak,
    Image
)
from reportlab.lib.units import inch
load_dotenv()

client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY")
)

app = Flask(__name__)

@app.errorhandler(500)
def internal_server_error(error):
    print("Internal Server Error:", str(error))

    return jsonify({
        "status": "error",
        "message": "Something went wrong. Please try again later."
    }), 500

app.secret_key = os.getenv("FLASK_SECRET_KEY")

if not app.secret_key:
    raise RuntimeError("FLASK_SECRET_KEY is missing from .env")

frontend_url = os.getenv("FRONTEND_URL")

allowed_origins = ["http://localhost:5173"]

if frontend_url:
    allowed_origins.append(frontend_url)

CORS(
    app,
    supports_credentials=True,
    origins=allowed_origins
)
is_production = os.getenv("APP_ENV") == "production"

app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="None" if is_production else "Lax",
    SESSION_COOKIE_SECURE=is_production
)

limiter = Limiter(
    get_remote_address,
    app=app,
    default_limits=["1000 per day", "200 per hour"],
    storage_uri="memory://"
)

# Initialize PostgreSQL database
init_db()
@app.route("/api/signup", methods=["POST"])
def signup():
    data = request.get_json(silent=True) or {}

    name = data.get("name", "").strip()
    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    if not name or not email or not password:
        return jsonify({
            "status": "error",
            "message": "All fields are required."
        }), 400

    if len(password) < 8:
        return jsonify({
            "status": "error",
            "message": "Password must be at least 8 characters."
        }), 400

    connection = get_db_connection()

    try:
        cursor = connection.cursor()

        cursor.execute(
            "SELECT id FROM users WHERE email = %s",
            (email,)
        )

        if cursor.fetchone():
            return jsonify({
                "status": "error",
                "message": "Email already registered."
            }), 409

        password_hash = generate_password_hash(password)

        cursor.execute("""
            INSERT INTO users (name, email, password_hash, created_at)
            VALUES (%s, %s, %s, %s)
            RETURNING id
        """, (
            name,
            email,
            password_hash,
            datetime.now(timezone.utc).isoformat()
        ))

        user = cursor.fetchone()
        connection.commit()

        return jsonify({
            "status": "success",
            "message": "Account created successfully.",
            "user_id": user["id"]
        }), 201

    except Exception:
        connection.rollback()
        app.logger.exception("Signup failed")
        return jsonify({
            "status": "error",
            "message": "Unable to create account."
        }), 500

    finally:
        connection.close()

@app.route("/api/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}

    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    if not email or not password:
        return jsonify({
            "status": "error",
            "message": "Email and password are required."
        }), 400

    connection = get_db_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT id, name, email, password_hash
            FROM users
            WHERE email = %s
        """, (email,))

        user = cursor.fetchone()

        if not user or not check_password_hash(
            user["password_hash"], password
        ):
            return jsonify({
                "status": "error",
                "message": "Invalid email or password."
            }), 401

        session.clear()
        session["user_id"] = user["id"]

        return jsonify({
            "status": "success",
            "message": "Login successful.",
            "user": {
                "id": user["id"],
                "name": user["name"],
                "email": user["email"]
            }
        }), 200

    except Exception:
        app.logger.exception("Login failed")
        return jsonify({
            "status": "error",
            "message": "Unable to login."
        }), 500

    finally:
        connection.close()

@app.route("/api/me", methods=["GET"])
def get_current_user():
    user_id = session.get("user_id")

    if not user_id:
        return jsonify({
            "status": "error",
            "message": "Not logged in."
        }), 401

    connection = get_db_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT id, name, email, phone_number, bio, college, created_at
            FROM users
            WHERE id = %s
        """, (user_id,))

        user = cursor.fetchone()

        if not user:
            session.clear()
            return jsonify({
                "status": "error",
                "message": "User not found."
            }), 401

        return jsonify({
            "status": "success",
            "user": {
                "id": user["id"],
                "name": user["name"],
                "email": user["email"],
                "phone_number": user["phone_number"],
                "bio": user["bio"],
                "college": user["college"],
                "created_at": user["created_at"]
            }
        }), 200

    finally:
        connection.close()

@app.route("/api/profile/update", methods=["PUT"])
def update_profile():
    user_id = session.get("user_id")

    if not user_id:
        return jsonify({
            "status": "error",
            "message": "Not logged in."
        }), 401

    data = request.get_json() or {}

    name = data.get("name", "").strip()
    phone_number = data.get("phone_number", "").strip()
    bio = data.get("bio", "").strip()
    college = data.get("college", "").strip()

    if not name:
        return jsonify({
            "status": "error",
            "message": "Name cannot be empty."
        }), 400

    if len(name) > 100:
        return jsonify({
            "status": "error",
            "message": "Name is too long."
        }), 400

    if len(phone_number) > 20:
        return jsonify({
            "status": "error",
            "message": "Phone number is too long."
        }), 400

    if len(bio) > 500:
        return jsonify({
            "status": "error",
            "message": "Bio cannot exceed 500 characters."
        }), 400

    if len(college) > 150:
        return jsonify({
            "status": "error",
            "message": "College name is too long."
        }), 400

    connection = get_db_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            UPDATE users
            SET name = %s,
                phone_number = %s,
                bio = %s,
                college = %s
            WHERE id = %s
        """, (name, phone_number, bio, college, user_id))

        connection.commit()

        return jsonify({
            "status": "success",
            "message": "Profile updated successfully.",
            "user": {
                "name": name,
                "phone_number": phone_number,
                "bio": bio,
                "college": college
            }
        }), 200

    except Exception:
        connection.rollback()

        return jsonify({
            "status": "error",
            "message": "Unable to update profile."
        }), 500

    finally:
        connection.close()
@app.route("/api/profile/change-password", methods=["PUT"])
def change_password():
    user_id = session.get("user_id")

    if not user_id:
        return jsonify({
            "status": "error",
            "message": "Not logged in."
        }), 401

    data = request.get_json() or {}

    current_password = data.get("current_password", "")
    new_password = data.get("new_password", "")
    confirm_password = data.get("confirm_password", "")

    if not all([current_password, new_password, confirm_password]):
        return jsonify({
            "status": "error",
            "message": "All password fields are required."
        }), 400

    if len(new_password) < 8:
        return jsonify({
            "status": "error",
            "message": "New password must be at least 8 characters."
        }), 400

    if new_password != confirm_password:
        return jsonify({
            "status": "error",
            "message": "New passwords do not match."
        }), 400

    if current_password == new_password:
        return jsonify({
            "status": "error",
            "message": "New password must be different from current password."
        }), 400

    connection = get_db_connection()

    try:
        cursor = connection.cursor()

        cursor.execute(
            "SELECT password_hash FROM users WHERE id = %s",
            (user_id,)
        )

        user = cursor.fetchone()

        if not user or not check_password_hash(
            user["password_hash"], current_password
        ):
            return jsonify({
                "status": "error",
                "message": "Current password is incorrect."
            }), 400

        new_password_hash = generate_password_hash(new_password)

        cursor.execute("""
            UPDATE users
            SET password_hash = %s
            WHERE id = %s
        """, (new_password_hash, user_id))

        connection.commit()

        return jsonify({
            "status": "success",
            "message": "Password changed successfully."
        }), 200

    except Exception:
        connection.rollback()
        return jsonify({
            "status": "error",
            "message": "Unable to change password."
        }), 500

    finally:
        connection.close()

@app.route("/api/logout", methods=["POST"])
def logout():
    session.clear()

    return jsonify({
        "status": "success",
        "message": "Logged out successfully."
    }), 200    

        


@app.route("/")
def home():
    return "BriefReady Backend is Running!"


@app.route("/api/health")
def health():
    return {
        "status": "success",
        "message": "BriefReady API is connected!"
    }

# Fetch project details for client clarification form
@app.route("/api/client/<token>", methods=["GET"])
def get_client_project(token):

    connection = get_db_connection()

    try:
        project = connection.execute(
            """
            SELECT
    p.id,
    p.project_name,
    p.client_request,
    p.analysis_json,
    cr.answers_json
FROM projects p
LEFT JOIN LATERAL (
    SELECT answers_json
    FROM client_responses
    WHERE project_id = p.id
    ORDER BY submitted_at DESC
    LIMIT 1
) cr ON TRUE
WHERE p.client_token = %s
            """,
            (token,)
        ).fetchone()

        if not project:
            return jsonify({
                "status": "error",
                "message": "Invalid or expired client link."
            }), 404

        analysis = json.loads(project["analysis_json"])

        saved_answers = project["answers_json"]

        if isinstance(saved_answers, str):
            saved_answers = json.loads(saved_answers)

        saved_answers = saved_answers or {}

        return jsonify({
            "status": "success",
            "project": {
                "id": project["id"],
                "project_name": project["project_name"],
                "client_request": project["client_request"],
                "clarification_questions": analysis.get(
                    "clarification_questions", []
                    
                ),
                   "answers": saved_answers

            }
        })

    except json.JSONDecodeError:

        return jsonify({
            "status": "error",
            "message": "Unable to load project details."
        }), 500

    except Exception as e:

        print("Client Project Error:", str(e))

        return jsonify({
            "status": "error",
            "message": "Something went wrong while loading the project."
        }), 500

    finally:
        connection.close()

# Save client clarification answers
@app.route("/api/client/<token>/submit", methods=["POST"])
def submit_client_answers(token):

    data = request.get_json()

    if not data or not isinstance(data.get("answers"), dict):
        return jsonify({
            "status": "error",
            "message": "Valid answers are required."
        }), 400

    answers = data["answers"]

    connection = get_db_connection()

    try:
        project = connection.execute(
            "SELECT id FROM projects WHERE client_token = %s",
            (token,)
        ).fetchone()

        if not project:
            return jsonify({
                "status": "error",
                "message": "Invalid client link."
            }), 404

        cursor = connection.cursor()

        cursor.execute("""
            INSERT INTO client_responses (
                project_id,
                answers_json,
                submitted_at
            )
            VALUES (%s, %s, %s)
        """, (
            project["id"],
            json.dumps(answers),
            datetime.now(timezone.utc).isoformat()
        ))

        connection.commit()

        return jsonify({
            "status": "success",
            "message": "Your answers have been submitted successfully!"
        })

    except Exception as e:

        connection.rollback()
        print("Client Submission Error:", str(e))

        return jsonify({
            "status": "error",
            "message": "Unable to save your answers."
        }), 500

    finally:
        connection.close()
# Fetch client responses for freelancer dashboard
@app.route("/api/project/<int:project_id>/responses", methods=["GET"])
def get_client_responses(project_id):
    user_id = session.get("user_id")

    if not user_id:
        return jsonify({
            "status": "error",
            "message": "Please login first."
        }), 401
    connection = get_db_connection()

    try:
        project = connection.execute(
            """
            SELECT id, project_name
            FROM projects
            WHERE id = %s AND user_id = %s
            """,
            (project_id, user_id)
        ).fetchone()

        if not project:
            return jsonify({
                "status": "error",
                "message": "Project not found."
            }), 404

        responses = connection.execute(
            """
            SELECT answers_json, submitted_at
            FROM client_responses
            WHERE project_id = %s
            ORDER BY id DESC
            """,
           (project_id,)
        ).fetchall()

        response_list = []

        for row in responses:
            response_list.append({
                "answers": json.loads(row["answers_json"]),
                "submitted_at": row["submitted_at"]
            })

        return jsonify({
            "status": "success",
            "project": {
                "id": project["id"],
                "project_name": project["project_name"]
            },
            "responses": response_list
        })

    except Exception as e:
        print("Fetch Responses Error:", str(e))

        return jsonify({
            "status": "error",
            "message": "Unable to fetch client responses."
        }), 500

    finally:
        connection.close()

# Fetch complete project details for freelancer Project View
@app.route("/api/project/<int:project_id>", methods=["GET"])
def get_project_details(project_id):
    user_id = session.get("user_id")

    if not user_id:
        return jsonify({
            "status": "error",
            "message": "Please login first."
        }), 401
    connection = get_db_connection()

    try:
        project = connection.execute(
            """
            SELECT id, project_name, client_request,
       analysis_json, client_token, created_at
FROM projects
            WHERE id = %s AND user_id = %s
            """,
           (project_id, user_id)
        ).fetchone()

        if not project:
            return jsonify({
                "status": "error",
                "message": "Project not found."
            }), 404

        analysis = json.loads(project["analysis_json"] or "{}")

        # Fetch client responses
        responses = connection.execute(
            """
            SELECT answers_json, submitted_at
            FROM client_responses
            WHERE project_id = %s
            ORDER BY id DESC
            """,
            (project_id,)
        ).fetchall()

        response_list = []

        for row in responses:
            response_list.append({
                "answers": json.loads(row["answers_json"]),
                "submitted_at": row["submitted_at"]
            })

        # Fetch generated project brief
        brief_row = connection.execute(
            """
            SELECT brief_json, status, created_at, updated_at
            FROM project_briefs
            WHERE project_id = %s
            """,
            (project_id,)
        ).fetchone()

        brief_data = None

        if brief_row:
            brief_data = {
                "content": json.loads(brief_row["brief_json"]),
                "status": brief_row["status"],
                "created_at": brief_row["created_at"],
                "updated_at": brief_row["updated_at"]
            }

        # Fetch client review status
        review_row = connection.execute(
            """
            SELECT approval_status, client_feedback,
                   created_at, reviewed_at
            FROM project_previews
            WHERE project_id = %s
            """,
            (project_id,)
        ).fetchone()

        review_data = None

        if review_row:
            review_data = {
                "approval_status": review_row["approval_status"],
                "client_feedback": review_row["client_feedback"],
                "created_at": review_row["created_at"],
                "reviewed_at": review_row["reviewed_at"]
            }

        return jsonify({
            "status": "success",
            "project": {
                "id": project["id"],
                "project_name": project["project_name"],
                "client_request": project["client_request"],
                "client_token": project["client_token"],
                "created_at": project["created_at"],
                "analysis": analysis,
                "responses": response_list,
                "brief": brief_data,
                "client_review": review_data
            }
        })

    except Exception as e:
        print("Project Details Error:", str(e))

        return jsonify({
            "status": "error",
            "message": "Unable to fetch project details."
        }), 500

    finally:
        connection.close()
# Fetch all projects for freelancer dashboard
@app.route("/api/projects", methods=["GET"])
def get_all_projects():

    user_id = session.get("user_id")

    if not user_id:
        return jsonify({
            "status": "error",
            "message": "Please login first."
        }), 401

    connection = get_db_connection()

    try:
        projects = connection.execute("""
            SELECT
                p.id,
                p.project_name,
                p.created_at,
                p.analysis_json,
                cr.project_id AS response_project_id,
                cr.answers_json,
                cr.submitted_at

            FROM projects p

            LEFT JOIN LATERAL (
                SELECT
                    project_id,
                    answers_json,
                    submitted_at
                FROM client_responses
                WHERE project_id = p.id
                ORDER BY id DESC
                LIMIT 1
            ) cr ON TRUE

            WHERE p.user_id = %s
            ORDER BY p.id DESC

        """, (user_id,)).fetchall()

        project_list = []

        for project in projects:

            has_response = (
                project["response_project_id"] is not None
            )

            answers = {}

            if has_response:
                answers = json.loads(
                    project["answers_json"]
                )

            analysis = json.loads(
                project["analysis_json"] or "{}"
            )

            project_list.append({
                "id": project["id"],
                "project_name": project["project_name"],
                "created_at": project["created_at"],
                "has_response": has_response,
                "answers": answers,
                "clarification_questions": analysis.get(
                    "clarification_questions", []
                ),
                "submitted_at": project["submitted_at"]
            })

        return jsonify({
            "status": "success",
            "projects": project_list
        })

    except Exception:
        app.logger.exception("Dashboard Error")

        return jsonify({
            "status": "error",
            "message": "Unable to fetch projects."
        }), 500

    finally:
        connection.close()
@app.route("/api/test-gemini", methods=["GET"])
def test_gemini():
    if os.getenv("APP_ENV") == "production":
        return jsonify({
            "status": "error",
            "message": "Gemini test endpoint is disabled in production."
        }), 403
    try:
        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents="Reply with exactly: Gemini connection successful."
        )

        return jsonify({
            "status": "success",
            "message": response.text
        })

    except Exception as e:
        print("Gemini API Error:", str(e))

        return jsonify({
            "status": "error",
            "message": "Gemini connection failed. Check backend terminal."
        }), 500


def normalize_text(text):
    """Normalize text for quote verification."""
    return re.sub(r"\s+", " ", text).strip().lower()



@app.route("/api/analyze", methods=["POST"])
@limiter.limit("5 per hour")
def analyze_project():
    user_id = session.get("user_id")

    if not user_id:
            return jsonify({
                "status": "error",
                "message": "Please login first."
            }), 401

    try:
        data = request.get_json(silent=True)

        if not data:
            return jsonify({
                "status": "error",
                "message": "No project data received."
            }), 400

        if not isinstance(data, dict):
            return jsonify({
        "status": "error",
        "message": "Invalid project data format."
    }), 400

        # Receive project information
        request_id = data.get("requestId")
        project_name = data.get("projectName")
        client_request = data.get("clientRequest")

        if not all(
            isinstance(value, str)
            for value in [request_id, project_name, client_request]
        ):
            return jsonify({
                "status": "error",
                "message": "Invalid input data types."
            }), 400

        request_id = request_id.strip()
        project_name = project_name.strip()
        client_request = client_request.strip()
        if not request_id:
            return jsonify({
                "status": "error",
                "message": "Request ID is required."
            }), 400

        if not project_name or not client_request:
            return jsonify({
                "status": "error",
                "message": "Project name and client request are required."
            }), 400

        # Check whether this request was already analyzed
        connection = get_db_connection()

        try:
            existing_project = connection.execute(
    """
    SELECT * FROM projects
    WHERE request_id = %s AND user_id = %s
    """,
    (request_id, user_id)
).fetchone()
        finally:
            connection.close()

        if existing_project:
            return jsonify({
                "status": "success",
                "project_id": existing_project["id"],
                "project_name": existing_project["project_name"],
                "client_token": existing_project["client_token"],
                "analysis": json.loads(existing_project["analysis_json"]),
                "duplicate": True
            })
        # Check for an existing project with identical details
        allow_duplicate = data.get("allowDuplicate", False)

        if not allow_duplicate:

            connection = get_db_connection()

            try:
                existing_projects = connection.execute("""
                SELECT id, project_name, client_request
                FROM projects
                WHERE user_id = %s
            """, (user_id,)).fetchall()

            finally:
                connection.close()

            for saved_project in existing_projects:

                same_name = (
                    normalize_text(saved_project["project_name"])
                    == normalize_text(project_name)
                )

                same_request = (
                    normalize_text(saved_project["client_request"])
                    == normalize_text(client_request)
                )

                if same_name and same_request:

                    return jsonify({
                        "status": "duplicate_found",
                        "message": (
                            "A project with the same name and "
                            "client request already exists."
                        ),
                        "existing_project": {
                            "id": saved_project["id"],
                            "name": saved_project["project_name"]
                        }
                    }), 409
        # Prepare vague terms dictionary
        vague_terms_text = json.dumps(VAGUE_TERMS, indent=2)

        # Gemini AI prompt
        prompt = f"""
You are BriefReady, an AI project requirement analysis assistant.

Your job is to identify what a client has clearly requested,
what needs clarification, and what information is missing.

ORIGINAL CLIENT REQUEST:
{client_request}

STRICT ANALYSIS RULES:

1. Never invent client requirements.

2. CONFIRMED:
A requirement explicitly mentioned in the original request
with enough detail to understand what the client wants.

3. UNCLEAR:
A requirement or preference that is mentioned but lacks
important details, contains vague language, or needs clarification.

4. MISSING:
An important project decision that is not mentioned
anywhere in the original request.

5. Every Confirmed and Unclear item must contain an exact
quote copied from the original request.

5A. Evidence must always be a continuous, uninterrupted
substring of the original client request.

5B. Never combine separate sentences or phrases into one
evidence quote.

5C. Never skip words or sentences within an evidence quote.

5D. Do not use ellipses (...) or paraphrase evidence.

5E. Prefer the shortest exact phrase that clearly supports
the requirement.

5F. Before returning JSON, verify that every evidence quote
appears continuously in the original client request.

5G. The project name is NOT part of the original client request.

5H. Never use the project name as evidence.

5I. Evidence must be copied exclusively from the
ORIGINAL CLIENT REQUEST section.

5J. Never use text from project metadata as evidence.

6. Never modify or invent evidence quotes.

7. Missing items must not contain evidence quotes.

8. Do not treat optional features as compulsory.

9. Do not automatically mark hosting, domain, payment,
authentication or other optional features as missing.
Include them only when relevant to the client's request.

10. Separate a clearly stated broad intention from its
unspecified implementation details.

For example:
- "I want a clothing website" = Confirmed business website requirement.
- "I want a modern website" = Unclear design preference.
- "I want customers to explore products" = Confirmed broad goal.
- Specific product filters or search functionality = Unclear
  if the client has not specified them.

11. Do not classify vague words as Confirmed merely because
the client has mentioned them.

12. "ASAP", "soon", "quickly" and similar expressions indicate
an unclear deadline, not an exact confirmed deadline.

POSSIBLE VAGUE TERMS DICTIONARY:

{vague_terms_text}

VAGUE TERM DETECTION RULES:

1. Use the dictionary above to identify possible vague words
and phrases in the original client request.

2. The dictionary is a reference, not a fixed or exhaustive list.
Identify other vague expressions even if they are not included.

3. Always understand the context before classifying a phrase.
A word may be precise in one context and vague in another.

4. Do not automatically mark a requirement Unclear just because
a dictionary word appears in the request.

5. If a vague expression describes a preference, identify what
specific information is still needed.

6. Do not create duplicate requirements in Confirmed and Unclear.
Separate broad confirmed intentions from their unclear details.

7. Preserve the exact original wording in evidence quotes.

8. For every Unclear item, explain why the wording is insufficient
and what information needs clarification.

ANALYZE THESE SIX KEY DETAILS:

1. Pages or sections
2. Features or functionality
3. Design preferences
4. Content responsibility
5. Deadline
6. Definition of Done (how the client will decide
that the project is complete)

For each key detail, assign exactly one status:
confirmed, unclear, or missing.

KEY DETAIL CLASSIFICATION RULES:

1. Evaluate each key detail independently.

2. CONFIRMED:
If the client has clearly mentioned the main requirement
for a key detail, classify it as Confirmed.

3. UNCLEAR:
If the client has mentioned a requirement but its main
intention or essential information is still ambiguous,
classify it as Unclear.

4. MISSING:
If the client has not mentioned anything related to
that key detail, classify it as Missing.

5. IMPORTANT:
Do not mark an entire key detail as Unclear just because
some additional implementation details are unspecified.

6. If the main requirement is clearly stated, keep its
key detail status as Confirmed. Identify unspecified
additional details separately as Unclear requirements.

7. Do not confuse optional enhancements with essential
requirements.

8. Do not downgrade a Confirmed requirement because the
client has not specified optional features.

CLASSIFICATION EXAMPLES:

Example 1:

Client request:
"Customers can browse products and place orders through WhatsApp."

Confirmed:
- Product browsing.
- WhatsApp ordering.

Key detail:
Features or functionality = Confirmed.

Unclear:
- Whether product categories are required.
- Whether search or filtering is required.

Example 2:

Client request:
"Customers should be able to explore my products smoothly."

Confirmed:
- Broad product exploration goal.

Unclear:
- Specific product browsing functionality.
- Expected navigation and interaction details.

Key detail:
Features or functionality = Unclear.

Example 3:

Client request:
"Use pink and white colors with a clean layout."

Confirmed:
- Pink and white color preference.
- Broad clean layout preference.

Unclear:
- Exact shades, typography, and layout structure.

Key detail:
Design preferences = Confirmed.

Example 4:

Client request:
"I want a beautiful and modern website."

Unclear:
- Specific visual style and design direction.

Key detail:
Design preferences = Unclear.

CONSISTENCY RULE:

The status in key_details must represent the overall
classification of that key detail.

If the main requirement is Confirmed and only optional
implementation details are Unclear, the key detail
status must remain Confirmed.

Do not mark a key detail Missing if any relevant
requirement has been mentioned in the original request.

DESIGN CLASSIFICATION RULE:

If the client provides at least one clear design preference,
such as colors, layout style, or visual direction,
classify Design preferences as Confirmed.

Do not classify a broad but understandable design preference
as Unclear just because exact typography, spacing, or layout
structure has not been specified.

Treat these additional specifications as optional clarification
questions, not as reasons to downgrade the main design preference.

Example:
"Use pink and white colors with a clean layout."

Confirmed:
- Pink and white color preference.
- Clean layout preference.

Optional clarification:
- Exact font.
- Exact shades.
- Spacing and layout structure.

Key detail status: Confirmed.

IMPORTANT CLASSIFICATION EXAMPLES:

1. If the client mentions a broad functionality goal but does
not specify its implementation, classify the key detail as UNCLEAR.

Example:
"I want customers to explore my products."

Features or functionality = UNCLEAR

Reason: Product exploration is requested, but specific features
such as search, filters, categories, or product details are
not specified.

2. Do not classify a key detail as MISSING if the client has
mentioned a related requirement, even if it is incomplete.

3. Broad intentions can appear under Confirmed Requirements,
while their incomplete implementation details appear under
Unclear Requirements.

4. Keep the key_details status consistent with the information
available in confirmed, unclear, and missing categories.

Do not mark a detail Missing if the client has mentioned it
in a vague or incomplete way. Use Unclear instead.

CLARIFICATION QUESTIONS:

- Blocker: Decisions required before development can begin.
- Important: Decisions that significantly affect the project.
- Nice to have: Optional refinements.

Questions must be relevant to the actual client request.
Avoid asking questions whose answers are already clearly provided.

MANDATORY CLARIFICATION QUESTION RULES:

1. Every key detail with status "missing" must generate at least one relevant clarification question.

2. Every key detail with status "unclear" must generate a question to resolve the ambiguity.

3. Deadline is a mandatory key detail. If the client has not provided a specific deadline, generate a clarification question asking for the expected project completion date.

4. If the client uses vague expressions such as "ASAP", "soon", or "quickly", ask for an exact target completion date.

5. Definition of Done must also generate a clarification question if it is missing.

6. Never silently skip a missing or unclear key detail.

7. Do not generate duplicate questions if the required information has already been clearly provided.

8. Ensure that every generated question has an appropriate priority and a reason.

Return ONLY valid JSON in this exact structure:

{{
    "confirmed": [
        {{
            "item": "Requirement description",
            "evidence": "Exact quote from original request"
        }}
    ],
    "unclear": [
        {{
            "item": "Unclear requirement",
            "evidence": "Exact quote from original request",
            "reason": "Why this requirement is unclear"
        }}
    ],
    "missing": [
        {{
            "item": "Missing detail",
            "reason": "Why this detail is needed"
        }}
    ],
    "key_details": [
        {{
            "key": "Pages or sections",
            "status": "confirmed"
        }},
        {{
            "key": "Features or functionality",
            "status": "confirmed"
        }},
        {{
            "key": "Design preferences",
            "status": "unclear"
        }},
        {{
            "key": "Content responsibility",
            "status": "missing"
        }},
        {{
            "key": "Deadline",
            "status": "missing"
        }},
        {{
            "key": "Definition of Done",
            "status": "missing"
        }}
    ],
    "clarification_questions": [
        {{
            "priority": "Blocker",
            "question": "Question for the client",
            "reason": "Why this question matters"
        }}
    ]
}}

Allowed statuses: confirmed, unclear, missing.

Allowed priorities: Blocker, Important, Nice to have.

Include all six key details exactly once.
"""

        # Generate AI analysis
        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt
        )

        # Clean AI response
        raw_response = response.text.strip()

        if raw_response.startswith("```"):
            raw_response = re.sub(
                r"^```(?:json)?\s*",
                "",
                raw_response,
                flags=re.IGNORECASE
            )

            raw_response = re.sub(
                r"\s*```$",
                "",
                raw_response
            )

        result = json.loads(raw_response)

        # Verify evidence quotes
        original_text = normalize_text(client_request)

        for category in ["confirmed", "unclear"]:

            for item in result.get(category, []):

                evidence = item.get("evidence", "")

                if (
                    not evidence
                    or normalize_text(evidence) not in original_text
                ):
                    print("Evidence verification failed:", repr(evidence))

                    return jsonify({
                        "status": "error",
                        "message": (
                            "AI generated evidence that could not "
                            "be verified. Please try again."
                        )
                    }), 422

        # Validate all six key details
        expected_keys = [
            "Pages or sections",
            "Features or functionality",
            "Design preferences",
            "Content responsibility",
            "Deadline",
            "Definition of Done"
        ]

        key_details = result.get("key_details", [])

        if len(key_details) != 6:
            return jsonify({
                "status": "error",
                "message": "AI returned an incomplete key details analysis."
            }), 422

        returned_keys = [
            detail.get("key") for detail in key_details
        ]

        if (
            len(set(returned_keys)) != 6
            or set(returned_keys) != set(expected_keys)
        ):
            return jsonify({
                "status": "error",
                "message": "AI returned incorrect key detail categories."
            }), 422

        allowed_statuses = [
            "confirmed",
            "unclear",
            "missing"
        ]

        for detail in key_details:

            if detail.get("status") not in allowed_statuses:
                return jsonify({
                    "status": "error",
                    "message": "AI returned an invalid requirement status."
                }), 422
        # Validate and organize clarification questions

        clarification_questions = result.get(
            "clarification_questions", []
        )

        if not isinstance(clarification_questions, list):
            return jsonify({
                "status": "error",
                "message": "AI returned invalid clarification questions."
            }), 422

        key_status_map = {
            detail["key"]: detail["status"]
            for detail in key_details
        }

        question_templates = {
            "Pages or sections": {
                "question": "Which pages or sections should the project include?",
                "reason": "The page structure is needed to define the project scope.",
                "keywords": ["page", "pages", "section", "sections", "home", "about", "contact"]
            },
            "Features or functionality": {
                "question": "What specific features or functionality do you need?",
                "reason": "Clear functionality requirements are needed before development.",
                "keywords": ["feature", "functionality", "function", "product", "explore", "browse", "search", "filter", "interaction"]
            },
            "Design preferences": {
                "question": "What visual style, colors, layout, or design direction do you prefer?",
                "reason": "Design preferences are needed to establish the website's visual direction.",
                "keywords": ["design", "visual", "style", "color", "colour", "layout", "typography", "appearance", "theme", "modern", "beautiful"]
            },
            "Content responsibility": {
                "question": "Who will provide the text, images, and other website content?",
                "reason": "Content responsibility must be clear before development.",
                "keywords": ["content", "text", "image", "images", "photo", "photos", "description", "provide"]
            },
            "Deadline": {
                "question": "What is your expected project completion date?",
                "reason": "The expected deadline is required to plan the project timeline.",
                "keywords": ["deadline", "completion date", "target date", "timeline", "delivery date"]
            },
            "Definition of Done": {
                "question": "What criteria will you use to consider this project successfully completed?",
                "reason": "Clear completion criteria are needed to confirm project success.",
                "keywords": ["criteria", "success", "successfully", "completed", "completion", "finished", "ready to launch"]
            }
        }

        allowed_priorities = [
            "Blocker",
            "Important",
            "Nice to have"
        ]

        # Validate AI-generated questions

        for question in clarification_questions:

            if (
                not isinstance(question, dict)
                or not isinstance(question.get("question"), str)
                or not question["question"].strip()
                or not isinstance(question.get("reason"), str)
                or not question["reason"].strip()
                or question.get("priority") not in allowed_priorities
            ):
                return jsonify({
                    "status": "error",
                    "message": "AI returned an invalid clarification question."
                }), 422

        # Identify which category each question belongs to

        organized_questions = []
        covered_categories = set()

        for question in clarification_questions:

            question_text = (
                question["question"] + " " + question["reason"]
            ).lower()

            matched_category = None

            for key, template in question_templates.items():

                if any(
                    keyword in question_text
                    for keyword in template["keywords"]
                ):
                    matched_category = key
                    break

            # Remove duplicate questions for the same category

            if matched_category:

                if matched_category in covered_categories:
                    continue

                covered_categories.add(matched_category)

            organized_questions.append(question)

        clarification_questions = organized_questions

        # Add questions for every missing or unclear category

        for key, status in key_status_map.items():

            if (
                status in ["missing", "unclear"]
                and key not in covered_categories
            ):

                template = question_templates[key]

                priority = (
                    "Blocker"
                    if key in ["Pages or sections", "Deadline"]
                    else "Important"
                )

                clarification_questions.append({
                    "priority": priority,
                    "question": template["question"],
                    "reason": template["reason"]
                })

        result["clarification_questions"] = clarification_questions
        # Calculate readiness score
        confirmed_count = sum(
            1 for detail in key_details
            if detail.get("status") == "confirmed"
        )

        readiness_percentage = round(
            (confirmed_count / 6) * 100
        )

        result["readiness_score"] = {
            "confirmed": confirmed_count,
            "total": 6,
            "percentage": readiness_percentage
        }

        # Generate unique client sharing token
        client_token = secrets.token_urlsafe(24)

        # Save project and analysis in PostgreSQL
        connection = get_db_connection()

        try:
            cursor = connection.cursor()
            user_id = session.get("user_id")

            if not user_id:
                    return jsonify({
                        "status": "error",
                        "message": "Please login first."
                    }), 401
            cursor.execute("""
    INSERT INTO projects (
        project_name,
        client_request,
        analysis_json,
        client_token,
        request_id,
        created_at,
        user_id
    )
    VALUES (%s, %s, %s, %s, %s, %s, %s)
    RETURNING id
""", (
    project_name,
    client_request,
    json.dumps(result),
    client_token,
    request_id,
    datetime.now(timezone.utc).isoformat(),
    user_id
))

            project_id = cursor.fetchone()["id"]

            connection.commit()

        except psycopg.IntegrityError:

            # Handle duplicate request ID
            connection.rollback()

            existing_project = connection.execute(
                    """
                    SELECT * FROM projects
                    WHERE request_id = %s AND user_id = %s
                    """,
                    (request_id, user_id)
                ).fetchone()

            if existing_project:
                return jsonify({
                    "status": "success",
                    "project_id": existing_project["id"],
                    "project_name": existing_project["project_name"],
                    "client_token": existing_project["client_token"],
                    "analysis": json.loads(existing_project["analysis_json"]),
                    "duplicate": True
                })

            raise

        finally:
            connection.close()

        # Return successful analysis
        return jsonify({
            "status": "success",
            "project_id": project_id,
            "project_name": project_name,
            "client_token": client_token,
            "analysis": result,
            "duplicate": False
        })

    except json.JSONDecodeError:

        print("AI returned invalid JSON.")

        return jsonify({
            "status": "error",
            "message": "AI returned an invalid JSON response. Please try again."
        }), 500

    except Exception as e:

        print("Analysis Error:", str(e))

        return jsonify({
            "status": "error",
            "message": "Project analysis failed. Check backend terminal."
        }), 500
@app.route("/api/project/<int:project_id>/generate-brief", methods=["POST"])
@limiter.limit("5 per hour")
def generate_project_brief(project_id):

    try:
        user_id = session.get("user_id")

        if not user_id:
            return jsonify({
                "status": "error",
                "message": "Please login first."
            }), 401
        # Fetch project and latest client response
        connection = get_db_connection()

        try:
            project = connection.execute(
    "SELECT * FROM projects WHERE id = %s AND user_id = %s",
    (project_id, user_id)
).fetchone()

            if not project:
                return jsonify({
                    "status": "error",
                    "message": "Project not found."
                }), 404

            latest_response = connection.execute("""
                SELECT * FROM client_responses
                WHERE project_id = %s
                ORDER BY id DESC
                LIMIT 1
            """, (project_id,)).fetchone()

            if not latest_response:
                return jsonify({
                    "status": "error",
                    "message": "Client has not submitted any answers yet."
                }), 400

            # Extract project information
            project_name = project["project_name"]
            client_request = project["client_request"]

            analysis = json.loads(project["analysis_json"])

            answers = json.loads(
                latest_response["answers_json"]
            )

            submitted_at = latest_response["submitted_at"]

        finally:
            connection.close()

        # Map client answers to their respective questions
        clarification_questions = analysis.get(
            "clarification_questions", []
        )

        question_answers = []

        for index, question in enumerate(clarification_questions):

            answer = answers.get(str(index), "").strip()

            question_answers.append({
                "question": question.get("question", ""),
                "priority": question.get("priority", ""),
                "reason": question.get("reason", ""),
                "client_answer": answer if answer else None
            })

        # Prepare AI prompt
        prompt = f"""
You are BriefReady, an AI project brief generation assistant.

Your task is to generate an updated project brief using
the original client request and the client's clarification answers.

PROJECT NAME:
{project_name}

ORIGINAL CLIENT REQUEST:
{client_request}

INITIAL AI ANALYSIS:
{json.dumps(analysis, indent=2)}

CLIENT CLARIFICATION QUESTIONS AND ANSWERS:
{json.dumps(question_answers, indent=2)}

ANSWER SUBMISSION DATE:
{submitted_at}

STRICT RULES:

1. SOURCE OF TRUTH:
Use only the original client request and meaningful client answers as sources of project requirements.

2. PRESERVE CONFIRMED REQUIREMENTS:
Every clearly stated requirement in the original request must be preserved in the generated brief.

Never downgrade an explicitly confirmed requirement simply because additional optional details are unspecified.

3. CLIENT ANSWER VALIDATION:
Evaluate every client answer against its corresponding clarification question.

An answer is meaningful only when it is relevant, understandable, and provides sufficient information.

4. IRRELEVANT ANSWERS:
If an answer is irrelevant, meaningless, incomplete, or does not address the question, do not convert it into a requirement.

Keep the corresponding detail under pending_clarifications.

5. UNANSWERED QUESTIONS:
If the client has not answered a question, keep the related information pending confirmation.

6. CONFIRMED STATUS:
Use "confirmed" only when the requirement is explicitly supported by the original request or a meaningful client answer.

7. PENDING CONFIRMATION:
Use "pending_confirmation" when information is:
- Not provided.
- Vague or incomplete.
- Based on an irrelevant answer.
- Conflicting or insufficient to make a reliable decision.

8. EVIDENCE AND SOURCE:
Every requirement must identify its actual source:
- "Original request"
- "Client answer"

Never claim that information came from a client answer if it was already present in the original request.

9. PAGES AND SECTIONS:
Do not invent website pages.

Include only pages explicitly requested or clearly established by meaningful client answers.

If the client has not specified the page structure, use an empty pages_or_sections array and add the missing decision to pending_clarifications.

10. FEATURES:
Preserve explicitly requested features.

Do not add assumed functionality such as shopping carts, login systems, search filters, payment gateways, or booking systems unless supported by the available information.

11. DESIGN REQUIREMENTS:
Preserve clearly specified colors, layout preferences, themes, and visual styles.

Do not downgrade a clear design preference because exact fonts, spacing, or shades are unspecified.

Keep unspecified design refinements separate from confirmed preferences.

12. CONTENT REQUIREMENTS:
Include only content responsibilities explicitly established by the original request or meaningful client answers.

Do not assume that the freelancer or client will provide images, text, descriptions, or other content.

13. TECHNICAL REQUIREMENTS:
Include only explicitly established technical requirements.

Do not assume frameworks, programming languages, hosting, domains, databases, payment providers, or authentication systems.

14. DEADLINE:
Only mark a deadline as confirmed when an actual date or sufficiently specific timeline is provided.

Expressions such as ASAP, soon, or quickly must remain pending confirmation.

15. DELIVERABLES:
Include deliverables directly supported by the available project information.

Do not automatically convert every feature into a separate deliverable.

16. CONFLICTING INFORMATION:
If the original request and client answers contradict each other, do not choose one arbitrarily.

Mention the conflicting information under pending_clarifications.

17. PROJECT OVERVIEW:
Summarize the project using only established requirements.

Do not introduce features, technologies, or assumptions in the overview.

18. EMPTY SECTIONS:
Use empty arrays when no reliable information is available.

Do not invent content to fill empty sections.

19. CONSISTENCY:
Ensure that the project overview, pages, features, design, content, technical requirements, deadline, deliverables, and pending clarifications do not contradict each other.

20. FINAL VALIDATION:
Before returning JSON, verify that:
- All confirmed original requirements are preserved.
- Irrelevant answers have not become requirements.
- Unanswered questions remain pending.
- No unsupported features or pages have been added.
- Every source attribution is accurate.
- No conflicting information has been silently ignored.

RETURN ONLY VALID JSON.

Use this exact structure:

{{
    "project_overview": "Short description of the project",

    "pages_or_sections": [
        {{
            "name": "Page or section name",
            "details": "What this page should contain",
            "status": "confirmed",
            "source": "Original request or client answer"
        }}
    ],

    "features": [
        {{
            "name": "Feature name",
            "details": "Feature description",
            "status": "confirmed",
            "source": "Original request or client answer"
        }}
    ],

    "design_requirements": [
        {{
            "requirement": "Design preference",
            "status": "confirmed",
            "source": "Original request or client answer"
        }}
    ],

    "content_requirements": [
        {{
            "requirement": "Content requirement",
            "status": "confirmed",
            "source": "Original request or client answer"
        }}
    ],

    "technical_requirements": [
        {{
            "requirement": "Technical requirement",
            "status": "pending_confirmation",
            "source": "Not specified"
        }}
    ],

    "deadline": {{
        "value": "Deadline or Not specified",
        "status": "pending_confirmation"
    }},

    "deliverables": [
        {{
            "item": "Deliverable",
            "status": "confirmed"
        }}
    ],

    "pending_clarifications": [
        {{
            "item": "Information requiring confirmation",
            "reason": "Why confirmation is needed"
        }}
    ]
}}

ALLOWED REQUIREMENT STATUSES:
- confirmed
- pending_confirmation

Use pending_confirmation whenever information is not
sufficiently established.

Do not add information simply to fill an empty section.
Use empty arrays where no information is available.
"""
        # Generate updated brief using Gemini with retry handling

        response = None

        for attempt in range(3):
            try:
                response = client.models.generate_content(
                    model="gemini-3.5-flash-lite",
                    contents=prompt
                )
                break

            except Exception as e:
                error_text = str(e).upper()

                temporary_errors = [
                    "503",
                    "UNAVAILABLE",
                    "429",
                    "RESOURCE_EXHAUSTED",
                    "500",
                    "502",
                    "504",
                    "HIGH DEMAND"
                ]

                is_temporary_error = any(
                    error in error_text
                    for error in temporary_errors
                )

                if not is_temporary_error:
                    raise

                if attempt == 2:
                    return jsonify({
                        "status": "error",
                        "message": "AI service is temporarily busy. Please try again in a minute."
                    }), 503

                wait_time = 2 * (attempt + 1)

                print(
                    f"Gemini temporarily unavailable. "
                    f"Retrying in {wait_time} seconds..."
                )

                time.sleep(wait_time)

        # Clean AI response

        raw_response = response.text.strip()

        if raw_response.startswith("```"):

            raw_response = re.sub(
                r"^```(?:json)?\s*",
                "",
                raw_response,
                flags=re.IGNORECASE
            )

            raw_response = re.sub(
                r"\s*```$",
                "",
                raw_response
            )

        brief = json.loads(raw_response)

        # Basic response validation

        required_sections = [
            "project_overview",
            "pages_or_sections",
            "features",
            "design_requirements",
            "content_requirements",
            "technical_requirements",
            "deadline",
            "deliverables",
            "pending_clarifications"
        ]

        for section in required_sections:
            if section not in brief:
                return jsonify({
                    "status": "error",
                    "message": f"Missing section: {section}"
                }), 422

        # Validate project overview

        if not isinstance(brief["project_overview"], str):
            return jsonify({
                "status": "error",
                "message": "Invalid project overview."
            }), 422

        # Validate list sections

        list_sections = [
            "pages_or_sections",
            "features",
            "design_requirements",
            "content_requirements",
            "technical_requirements",
            "deliverables",
            "pending_clarifications"
        ]

        for section in list_sections:
            if not isinstance(brief[section], list):
                return jsonify({
                    "status": "error",
                    "message": f"Invalid format in {section}."
                }), 422

        # Validate requirement statuses and sources

        allowed_statuses = [
            "confirmed",
            "pending_confirmation"
        ]

        allowed_sources = [
            "Original request",
            "Client answer",
            "Not specified"
        ]

        requirement_sections = [
            "pages_or_sections",
            "features",
            "design_requirements",
            "content_requirements",
            "technical_requirements"
        ]

        for section in requirement_sections:

            for item in brief[section]:

                if not isinstance(item, dict):
                    return jsonify({
                        "status": "error",
                        "message": f"Invalid item in {section}."
                    }), 422

                if item.get("status") not in allowed_statuses:
                    return jsonify({
                        "status": "error",
                        "message": f"Invalid status in {section}."
                    }), 422

                if item.get("source") not in allowed_sources:
                    return jsonify({
                        "status": "error",
                        "message": f"Invalid source in {section}."
                    }), 422

                if (
                    item.get("source") == "Not specified"
                    and item.get("status") != "pending_confirmation"
                ):
                    return jsonify({
                        "status": "error",
                        "message": "Unspecified requirements cannot be confirmed."
                    }), 422

        # Validate deliverables

        for item in brief["deliverables"]:

            if (
                not isinstance(item, dict)
                or not isinstance(item.get("item"), str)
                or item.get("status") not in allowed_statuses
            ):
                return jsonify({
                    "status": "error",
                    "message": "Invalid deliverable information."
                }), 422

        # Validate pending clarifications

        for item in brief["pending_clarifications"]:

            if (
                not isinstance(item, dict)
                or not isinstance(item.get("item"), str)
                or not isinstance(item.get("reason"), str)
            ):
                return jsonify({
                    "status": "error",
                    "message": "Invalid pending clarification."
                }), 422

        # Validate deadline

        deadline = brief["deadline"]

        if (
            not isinstance(deadline, dict)
            or not isinstance(deadline.get("value"), str)
            or deadline.get("status") not in allowed_statuses
        ):
            return jsonify({
                "status": "error",
                "message": "Invalid deadline information."
            }), 422

        # An unspecified deadline cannot be confirmed

        if (
            deadline["value"].strip().lower() == "not specified"
            and deadline["status"] != "pending_confirmation"
        ):
            return jsonify({
                "status": "error",
                "message": "An unspecified deadline cannot be confirmed."
            }), 422

        # Save or update the project brief

        now = datetime.now(timezone.utc).isoformat()

        connection = get_db_connection()

        try:
            existing_brief = connection.execute(
                "SELECT id FROM project_briefs WHERE project_id = %s",
                (project_id,)
            ).fetchone()

            if existing_brief:

                connection.execute("""
                    UPDATE project_briefs
                    SET brief_json = %s,
                        status = %s,
                        updated_at = %s
                    WHERE project_id = %s
                """, (
                    json.dumps(brief),
                    "draft",
                    now,
                    project_id
                ))

            else:

                connection.execute("""
                    INSERT INTO project_briefs (
                        project_id,
                        brief_json,
                        status,
                        created_at,
                        updated_at
                    )
                    VALUES (%s, %s, %s, %s, %s)
                """, (
                    project_id,
                    json.dumps(brief),
                    "draft",
                    now,
                    now
                ))

            connection.commit()

        finally:
            connection.close()

        return jsonify({
            "status": "success",
            "message": "Updated project brief generated successfully.",
            "project_id": project_id,
            "brief": brief
        })

    except json.JSONDecodeError:

        return jsonify({
            "status": "error",
            "message": "AI returned invalid JSON. Please try again."
        }), 500

    except Exception as e:

        print("Brief Generation Error:", str(e))

        return jsonify({
            "status": "error",
            "message": "Could not generate project brief."
        }), 500
@app.route("/api/project/<int:project_id>/save-brief", methods=["POST"])
def save_project_brief(project_id):

    try:
        data = request.get_json()

        if not data or not isinstance(data.get("brief"), dict):
            return jsonify({
                "status": "error",
                "message": "Invalid brief data."
            }), 400

        brief = data["brief"]
        brief_status = data.get("status", "draft")

        if brief_status not in ["draft", "finalized"]:
            return jsonify({
                "status": "error",
                "message": "Invalid brief status."
            }), 400

        now = datetime.now(timezone.utc).isoformat()

        user_id = session.get("user_id")

        if not user_id:
            return jsonify({
                "status": "error",
                "message": "Please login first."
            }), 401
        connection = get_db_connection()

        try:
            project = connection.execute(
    "SELECT id FROM projects WHERE id = %s AND user_id = %s",
    (project_id, user_id)
).fetchone()

            if not project:
                return jsonify({
                    "status": "error",
                    "message": "Project not found."
                }), 404

            existing_brief = connection.execute(
                "SELECT id FROM project_briefs WHERE project_id = %s",
                (project_id,)
            ).fetchone()

            if not existing_brief:
                return jsonify({
                    "status": "error",
                    "message": "Generate a brief before saving."
                }), 404

            connection.execute("""
                UPDATE project_briefs
                SET brief_json = %s,
                    status = %s,
                    updated_at = %s
                WHERE project_id = %s
            """, (
                json.dumps(brief),
                brief_status,
                now,
                project_id
            ))

            connection.commit()

        finally:
            connection.close()

        return jsonify({
            "status": "success",
            "message": "Project brief saved successfully.",
            "status_value": brief_status,
            "brief": brief
        })

    except Exception as e:

        print("Save Brief Error:", str(e))

        return jsonify({
            "status": "error",
            "message": "Could not save project brief."
        }), 500
@app.route("/api/project/<int:project_id>/generate-preview", methods=["POST"])
def generate_preview(project_id):
    user_id = session.get("user_id")

    if not user_id:
        return jsonify({
            "status": "error",
            "message": "Please login first."
        }), 401
    connection = get_db_connection()

    try:
        project = connection.execute(
    "SELECT id, project_name FROM projects WHERE id = %s AND user_id = %s",
    (project_id, user_id)
).fetchone()

        if not project:
            return jsonify({"error": "Project not found"}), 404

        brief = connection.execute(
            "SELECT brief_json, status FROM project_briefs WHERE project_id = %s",
            (project_id,)
        ).fetchone()

        if not brief:
            return jsonify({"error": "Please generate a project brief first"}), 400

        if brief["status"] != "finalized":
            return jsonify({"error": "Please finalize the brief before generating preview"}), 400

        brief_data = json.loads(brief["brief_json"])

        design_text = json.dumps(
    brief_data.get("design_requirements", []),
    ensure_ascii=False
)

        palette_prompt = f"""
        You are a professional website UI designer.

        Analyze these client design requirements:
        {design_text}

        Generate a harmonious website colour palette.

        STRICT RULES:
        1. Respect the client's explicitly requested colours.
        2. Support any colour and colour combination.
        3. If no colour is specified, choose a palette suitable for the project.
        4. Ensure good text readability and contrast.
        5. Return ONLY valid JSON without markdown.

        Required JSON format:
        {{
            "primary": "#HEXCODE",
            "secondary": "#HEXCODE",
            "background": "#HEXCODE",
            "text": "#HEXCODE"
        }}
        """

               # Safe default palette
        fallback_palette = {
            "primary": "#183D32",
            "secondary": "#E8DDC4",
            "background": "#F8F5ED",
            "text": "#26372F"
        }

        try:
            palette_response = client.models.generate_content(
    model="gemini-3.5-flash-lite",
    contents=palette_prompt
)

            palette_text = (palette_response.text or "").strip()

            # Remove markdown formatting if AI adds it
            palette_text = (
                palette_text
                .replace("```json", "")
                .replace("```JSON", "")
                .replace("```", "")
                .strip()
            )

            generated_palette = json.loads(palette_text)

            if not isinstance(generated_palette, dict):
                raise ValueError("Invalid palette format")

            # Validate HEX colour codes
            palette = {}

            for key, default_value in fallback_palette.items():
                color = generated_palette.get(key)

                is_valid = (
                    isinstance(color, str)
                    and len(color) == 7
                    and color.startswith("#")
                    and all(
                        char in "0123456789ABCDEFabcdef"
                        for char in color[1:]
                    )
                )

                palette[key] = color if is_valid else default_value

        except Exception as e:
            print("Palette Generation Error:", str(e))
            palette = fallback_palette.copy()
        preview_data = {
    "project_name": project["project_name"],
    "project_overview": brief_data.get("project_overview", ""),
    "pages_or_sections": brief_data.get("pages_or_sections", []),
    "features": brief_data.get("features", []),
    "design_requirements": brief_data.get("design_requirements", []),
    "content_requirements": brief_data.get("content_requirements", []),
    "deadline": brief_data.get("deadline", "Not specified"),
    "pending_clarifications": brief_data.get("pending_clarifications", []),
    "color_palette": palette
}

        preview_token = secrets.token_urlsafe(32)

        connection.execute(
    """
    INSERT INTO project_previews
    (project_id, preview_token, preview_json, approval_status, created_at)
    VALUES (%s, %s, %s, 'pending', %s)
    ON CONFLICT(project_id) DO UPDATE SET
        preview_token = excluded.preview_token,
        preview_json = excluded.preview_json,
        created_at = excluded.created_at
    """,
    (
        project_id,
        preview_token,
        json.dumps(preview_data),
        datetime.now(timezone.utc).isoformat()
    )
)

        connection.commit()

        return jsonify({
            "message": "Visual preview generated successfully",
            "preview_token": preview_token,
            "preview_url": f"/preview/{preview_token}"
        }), 201

    except Exception as e:
        connection.rollback()
        print("Generate Preview Error:", str(e))
        return jsonify({"error": "Unable to generate preview"}), 500

    finally:
        connection.close()
@app.route("/api/preview/<token>", methods=["GET"])
def get_preview(token):
    connection = get_db_connection()

    try:
        preview = connection.execute(
            """
            SELECT
                pp.project_id,
                pp.preview_json,
                pp.approval_status,
                pp.client_feedback,
                pp.created_at,
                pp.reviewed_at,
                p.project_name
            FROM project_previews pp
            JOIN projects p ON pp.project_id = p.id
            WHERE pp.preview_token = %s
            """,
            (token,)
        ).fetchone()

        if not preview:
            return jsonify({"error": "Preview not found"}), 404

        return jsonify({
            "project_id": preview["project_id"],
            "project_name": preview["project_name"],
            "preview": json.loads(preview["preview_json"]),
            "approval_status": preview["approval_status"],
            "client_feedback": preview["client_feedback"],
            "created_at": preview["created_at"],
            "reviewed_at": preview["reviewed_at"]
        }), 200

    except Exception as e:
        print("Get Preview Error:", str(e))
        return jsonify({"error": "Unable to load preview"}), 500

    finally:
        connection.close()
@app.route("/api/preview/<token>/review", methods=["POST"])
def review_preview(token):
    connection = get_db_connection()

    try:
        data = request.get_json(silent=True) or {}

        status = data.get("status")
        feedback = data.get("feedback", "").strip()

        if status not in ["approved", "changes_requested"]:
            return jsonify({
                "error": "Invalid review status"
            }), 400

        if status == "changes_requested" and not feedback:
            return jsonify({
                "error": "Please provide feedback for requested changes"
            }), 400

        preview = connection.execute(
            """
            SELECT id FROM project_previews
            WHERE preview_token = %s
            """,
            (token,)
        ).fetchone()

        if not preview:
            return jsonify({
                "error": "Preview not found"
            }), 404

        reviewed_at = datetime.now(timezone.utc).isoformat()

        connection.execute(
            """
            UPDATE project_previews
            SET approval_status = %s,
                client_feedback = %s,
                reviewed_at = %s
            WHERE preview_token = %s
            """,
            (status, feedback, reviewed_at, token)
        )

        connection.commit()
        saved_status = connection.execute(
        """
        SELECT approval_status, reviewed_at
        FROM project_previews
        WHERE preview_token = %s
        """,
        (token,)
        ).fetchone()

        print("SAVED APPROVAL:", dict(saved_status))

        return jsonify({
            "message": "Review submitted successfully",
            "approval_status": status,
            "client_feedback": feedback,
            "reviewed_at": reviewed_at
        }), 200

    except Exception as e:
        connection.rollback()
        print("Review Preview Error:", str(e))
        return jsonify({
            "error": "Unable to submit review"
        }), 500

    finally:
        connection.close()
# Delete a project and its associated data
@app.route("/api/project/<int:project_id>/delete", methods=["DELETE"])
def delete_project(project_id):
    if os.getenv("APP_ENV") == "production":
         return jsonify({
            "status": "error",
            "message": "Project deletion is disabled in the public demo."
        }), 403
    user_id = session.get("user_id")

    if not user_id:
        return jsonify({
            "status": "error",
            "message": "Please login first."
        }), 401
    connection = get_db_connection()

    try:
        # Check whether project exists
        project = connection.execute(
    "SELECT id FROM projects WHERE id = %s AND user_id = %s",
    (project_id, user_id)
).fetchone()

        if not project:
            return jsonify({
                "status": "error",
                "message": "Project not found."
            }), 404

        # Delete client responses
        connection.execute(
        "DELETE FROM client_responses WHERE project_id = %s",
        (project_id,)
        )

        # Delete generated project brief
        connection.execute(
        "DELETE FROM project_briefs WHERE project_id = %s",
        (project_id,)
        )

        # Delete visual preview
        connection.execute(
        "DELETE FROM project_previews WHERE project_id = %s",
        (project_id,)
        )

        # Finally delete the project
        connection.execute(
        "DELETE FROM projects WHERE id = %s",
        (project_id,)
        )

        connection.commit()

        return jsonify({
        "status": "success",
        "message": "Project deleted successfully."
        })

    except Exception as e:

        connection.rollback()
        print("Delete Project Error:", str(e))

        return jsonify({
            "status": "error",
            "message": "Unable to delete project."
        }), 500

    finally:
        connection.close()
@app.route("/api/project/<int:project_id>/export-pdf", methods=["POST"])
def export_project_pdf(project_id):
    user_id = session.get("user_id")

    if not user_id:
        return jsonify({
            "status": "error",
            "message": "Please login first."
        }), 401
    connection = get_db_connection()

    try:
        data = request.get_json() or {}

        preview_token = data.get("preview_token")
        screenshot = data.get("screenshot")
        preview_url = data.get("preview_url", "")

        if not preview_token:
            return jsonify({"error": "Preview token is required"}), 400

        # Fetch project
        project = connection.execute(
            """
            SELECT id, project_name
            FROM projects
            WHERE id = %s AND user_id = %s
            """,
            (project_id, user_id)
        ).fetchone()

        if not project:
            return jsonify({"error": "Project not found"}), 404

        # Fetch finalized brief
        brief = connection.execute(
            """
            SELECT brief_json, status
            FROM project_briefs
            WHERE project_id = %s
            """,
            (project_id,)
        ).fetchone()

        if not brief or brief["status"] != "finalized":
            return jsonify({
                "error": "Please finalize the project brief first."
            }), 400

        # Verify preview token
        preview_record = connection.execute(
            """
            SELECT preview_json, approval_status, client_feedback,
                   created_at, reviewed_at
            FROM project_previews
            WHERE project_id = %s AND preview_token = %s
            """,
            (project_id, preview_token)
        ).fetchone()

        if not preview_record:
            return jsonify({"error": "Invalid preview token"}), 404

        brief_data = json.loads(brief["brief_json"])

        # Create PDF in memory
        pdf_buffer = BytesIO()

        doc = SimpleDocTemplate(
            pdf_buffer,
            pagesize=A4,
            rightMargin=45,
            leftMargin=45,
            topMargin=45,
            bottomMargin=45
        )

       # Professional PDF Design System
        styles = getSampleStyleSheet()

        NAVY = colors.HexColor("#1F2937")
        TEAL = colors.HexColor("#367C7A")
        DARK_GREY = colors.HexColor("#374151")
        LIGHT_GREY = colors.HexColor("#F3F4F6")
        BORDER_GREY = colors.HexColor("#E5E7EB")
        WHITE = colors.white

        # Main document title
        title_style = ParagraphStyle(
        "CustomTitle",
        parent=styles["Title"],
        fontName="Helvetica-Bold",
        fontSize=25,
        leading=32,
        alignment=TA_CENTER,
        textColor=NAVY,
        spaceAfter=15
        )

        # Section headings
        heading_style = ParagraphStyle(
        "CustomHeading",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=14,
        leading=19,
        textColor=NAVY,
        spaceBefore=16,
        spaceAfter=10
        )

        # Normal content
        body_style = ParagraphStyle(
        "CustomBody",
        parent=styles["BodyText"],
        fontName="Helvetica",
        fontSize=10,
        leading=16,
        textColor=DARK_GREY,
        spaceAfter=6
        )

        # Small supporting text
        small_style = ParagraphStyle(
        "CustomSmall",
        parent=body_style,
        fontSize=8,
        leading=12,
        textColor=colors.HexColor("#6B7280")
        )

        # Subheadings
        subheading_style = ParagraphStyle(
        "CustomSubheading",
        parent=styles["Heading3"],
        fontName="Helvetica-Bold",
        fontSize=11,
        leading=15,
        textColor=TEAL,
        spaceBefore=8,
        spaceAfter=6
        )
        story = []

        def add_text(value, style=body_style):
            from xml.sax.saxutils import escape

            if value is None:
                value = "Not specified"

            story.append(
                Paragraph(escape(str(value)), style)
            )
            story.append(Spacer(1, 7))

            # Reusable Professional Table
        def add_info_table(headers, rows, col_widths=None):

            from xml.sax.saxutils import escape

            table_data = []

            # Header row
            table_data.append([
                Paragraph(
                    f"<b>{escape(str(header))}</b>",
                    body_style
                )
                for header in headers
            ])

            # Content rows
            for row in rows:
                table_data.append([
                    Paragraph(
                        escape(str(value if value is not None else "Not specified")),
                        body_style
                    )
                    for value in row
                ])

            table = Table(
                table_data,
                colWidths=col_widths,
                repeatRows=1,
                hAlign="LEFT"
            )

            table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), NAVY),
                ("TEXTCOLOR", (0, 0), (-1, 0), WHITE),
                ("BACKGROUND", (0, 1), (-1, -1), LIGHT_GREY),
                ("TEXTCOLOR", (0, 1), (-1, -1), DARK_GREY),
                ("GRID", (0, 0), (-1, -1), 0.5, BORDER_GREY),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ("TOPPADDING", (0, 0), (-1, -1), 9),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
            ]))

            story.append(table)
            story.append(Spacer(1, 14))

        def add_section(title, items):
            story.append(Paragraph(title, heading_style))

            if not items:
                add_text("Not specified")
                return

            if not isinstance(items, list):
                items = [items]

            for item in items:
                if isinstance(item, dict):
                    name = (
                        item.get("name")
                        or item.get("requirement")
                        or item.get("item")
                        or item.get("value")
                        or "Requirement"
                    )

                    status = item.get("status", "")
                    details = item.get("details", "")

                    text = str(name)

                    if details:
                        text += " — " + str(details)

                    if status:
                        text += " [" + str(status) + "]"

                    add_text("• " + text)

                else:
                    add_text("• " + str(item))

    # Professional Cover Page

        cover_tagline_style = ParagraphStyle(
            "CoverTagline",
            parent=body_style,
            fontSize=10,
            leading=16,
            alignment=TA_CENTER,
            textColor=TEAL,
            spaceAfter=12
        )

        cover_subtitle_style = ParagraphStyle(
            "CoverSubtitle",
            parent=body_style,
            fontSize=11,
            leading=17,
            alignment=TA_CENTER,
            textColor=DARK_GREY,
            spaceAfter=20
        )

        # Top spacing
        story.append(Spacer(1, 45))

        # Brand name
        story.append(
            Paragraph(
                "<b>BriefReady</b>",
                ParagraphStyle(
                    "BrandName",
                    parent=title_style,
                    fontSize=20,
                    textColor=TEAL,
                    spaceAfter=12
                )
            )
        )

        story.append(
            Paragraph(
                "PROJECT DOCUMENTATION",
                cover_tagline_style
            )
        )

        story.append(Spacer(1, 25))

        # Main document title
        story.append(
            Paragraph(
                "PROJECT PROPOSAL<br/>&amp; REQUIREMENTS DOCUMENT",
                title_style
            )
        )

        story.append(
            Paragraph(
                "A structured development blueprint based on client requirements.",
                cover_subtitle_style
            )
        )

        story.append(Spacer(1, 25))

        # Project information
        add_info_table(
            ["DOCUMENT DETAILS", "PROJECT INFORMATION"],
            [
                ["Project Name", project["project_name"]],
                ["Project ID", project["id"]],
                ["Document Type", "Project Proposal"],
                ["Generated By", "BriefReady"],
                ["Generated Date", datetime.now().strftime("%d %B %Y")],
                ["Project Status", "Finalized"]
            ],
            col_widths=[160, 345]
        )

        story.append(Spacer(1, 15))

        # Project overview
        story.append(
            Paragraph("PROJECT SUMMARY", heading_style)
        )

        overview = brief_data.get(
            "project_overview",
            "Project overview not specified."
        )

        if isinstance(overview, (list, dict)):
            overview = json.dumps(overview, ensure_ascii=False)

        add_text(str(overview))

        story.append(Spacer(1, 25))

        # Bottom branding
        story.append(
            Paragraph(
                "<b>IDEA  →  REQUIREMENTS  →  DEVELOPMENT</b>",
                ParagraphStyle(
                    "CoverFooter",
                    parent=body_style,
                    alignment=TA_CENTER,
                    fontSize=9,
                    textColor=TEAL
                )
            )
        )

        story.append(Spacer(1, 10))

        story.append(
            Paragraph(
                "Prepared and generated with BriefReady",
                ParagraphStyle(
                    "CoverBrandFooter",
                    parent=small_style,
                    alignment=TA_CENTER
                )
            )
        )

        story.append(PageBreak())

        # ==========================================
        # PAGE 2: WEBSITE STRUCTURE & FEATURES
        # ==========================================

        story.append(
            Paragraph("01. Website Structure", heading_style)
        )

        add_text(
            "This section defines the main pages of the website "
            "and their intended purpose. Each section contributes "
            "to the overall browsing experience."
        )

        add_section(
            "Pages and Sections",
            brief_data.get("pages_or_sections", [])
        )

        story.append(
            Paragraph("02. Functional Requirements", heading_style)
        )

        add_text(
            "Functional requirements describe what visitors should "
            "be able to do while interacting with the website."
        )

        add_section(
            "Required Features",
            brief_data.get("features", [])
        )

        story.append(
            Paragraph("Expected User Experience", subheading_style)
        )

        add_text(
            "The website should provide a clear navigation structure, "
            "easy access to its main sections and a straightforward "
            "experience for exploring the available products."
        )

        story.append(PageBreak())

        # ==========================================
        # PAGE 3: DESIGN, CONTENT & TECHNICAL
        # ==========================================

        story.append(
            Paragraph("03. Design Requirements", heading_style)
        )

        add_text(
            "The visual direction establishes the website's overall "
            "appearance, consistency and presentation style."
        )

        add_section(
            "Visual Design Specifications",
            brief_data.get("design_requirements", [])
        )

        story.append(
            Paragraph("04. Content Requirements", heading_style)
        )

        add_text(
            "Content requirements define the information and "
            "visual assets needed to present the products clearly."
        )

        add_section(
            "Content and Responsibilities",
            brief_data.get("content_requirements", [])
        )

        story.append(
            Paragraph("05. Technical Requirements", heading_style)
        )

        add_text(
            "Technical requirements describe the expected behaviour "
            "and compatibility of the final website."
        )

        add_section(
            "Technical Specifications",
            brief_data.get("technical_requirements", [])
        )

        story.append(PageBreak())

        # ==========================================
        # PAGE 4: TIMELINE & DELIVERABLES
        # ==========================================

        story.append(
            Paragraph("06. Project Timeline", heading_style)
        )

        add_text(
            "The following deadline is based on the information "
            "provided by the client."
        )

        add_section(
            "Expected Completion Date",
            brief_data.get("deadline", "Not specified")
        )

        story.append(
            Paragraph("Proposed Development Milestones", subheading_style)
        )

        add_text(
            "The following milestones represent a suggested "
            "development sequence. Actual dates and progress "
            "should be agreed upon separately."
        )

        add_info_table(
            ["Phase", "Activity"],
            [
                ["Phase 1", "Requirement review and project planning"],
                ["Phase 2", "Website structure and visual design"],
                ["Phase 3", "Feature development and integration"],
                ["Phase 4", "Testing, review and final delivery"]
            ],
            col_widths=[120, 385]
        )

        story.append(
            Paragraph("07. Project Deliverables", heading_style)
        )

        add_text(
            "The final delivery will be evaluated against the "
            "agreed project requirements and acceptance criteria."
        )

        add_section(
            "Deliverables Checklist",
            brief_data.get("deliverables", [])
        )

        story.append(PageBreak())

        # ==========================================
        # PAGE 5: VISUAL WEBSITE PREVIEW
        # ==========================================

        story.append(
            Paragraph("08. Visual Website Preview", heading_style)
        )

        add_text(
            "This section presents the visual representation "
            "of the proposed website based on the finalized "
            "project requirements."
        )

        if screenshot:
            try:
                image_data = screenshot.split(",", 1)[-1]

                image_bytes = base64.b64decode(
                    image_data,
                    validate=True
                )

                preview_image = Image(
                    BytesIO(image_bytes),
                    width=6.2 * inch,
                    height=6.0 * inch,
                    kind="proportional"
                )

                story.append(
                    KeepTogether([
                        preview_image,
                        Spacer(1, 10)
                    ])
                )

            except Exception:
                add_text(
                    "Preview screenshot could not be processed."
                )
        else:
            add_text(
                "Preview screenshot was not provided."
            )

        story.append(
            Paragraph("Interactive Preview", subheading_style)
        )

        add_text(
            "Use the following link to access the interactive "
            "website preview, when available."
        )

        if preview_url.startswith(("http://", "https://")):

            from xml.sax.saxutils import escape

            safe_url = escape(
                preview_url,
                {'"': "&quot;"}
            )

            story.append(
                Paragraph(
                    f'<link href="{safe_url}" color="blue">'
                    'Open Interactive Website Preview'
                    '</link>',
                    body_style
                )
            )
        else:
            add_text("Preview link not available.")

        story.append(PageBreak())

        # ==========================================
        # PAGE 6: CLARIFICATIONS & CLIENT APPROVAL
        # ==========================================

        story.append(
            Paragraph("09. Pending Clarifications", heading_style)
        )

        pending_items = brief_data.get(
            "pending_clarifications", []
        )

        if pending_items:
            add_section(
                "Requirements Awaiting Confirmation",
                pending_items
            )
        else:
            add_text(
                "All currently identified clarification questions "
                "have been answered. No pending clarifications "
                "were recorded at the time of document generation."
            )

        story.append(
    Paragraph("10. Acceptance Criteria", heading_style)
)

        add_text(
            "The website will be considered ready for final delivery "
            "when the following requirements have been implemented "
            "and verified against the agreed project scope."
        )

        acceptance_criteria = [
            {
                "name": "Website Pages",
                "requirement": "Home, About Us, Menu and Contact pages "
                            "should be available and working.",
                "status": "confirmed"
            },
            {
                "name": "Product Display",
                "requirement": "Customers should be able to explore "
                            "cakes and pastries through product displays.",
                "status": "confirmed"
            },
            {
                "name": "Responsive Design",
                "requirement": "The website should provide a usable "
                            "layout across desktop, tablet and mobile devices.",
                "status": "confirmed"
            },
            {
                "name": "Ordering Process",
                "requirement": "The agreed ordering process should "
                            "work as expected.",
                "status": "confirmed"
            },
            {
                "name": "Final Review",
                "requirement": "The completed website should be reviewed "
                            "against the agreed project requirements.",
                "status": "proposed"
            }
        ]

        add_section(
            "Completion Checklist",
            acceptance_criteria
        )
        story.append(
            Paragraph("11. Client Review & Approval", heading_style)
        )

        add_info_table(
            ["Review Information", "Current Status"],
            [
                [
                    "Approval Status",
                    preview_record["approval_status"] or "Pending"
                ],
                [
                    "Client Feedback",
                    preview_record["client_feedback"]
                    or "No feedback provided"
                ],
                [
                    "Preview Created",
                    str(preview_record["created_at"])
                ],
                [
                    "Review Date",
                    str(preview_record["reviewed_at"])
                    if preview_record["reviewed_at"]
                    else "Not reviewed"
                ]
            ],
            col_widths=[160, 345]
        )

        story.append(
            Paragraph("Document Summary", subheading_style)
        )

        add_text(
            "This document consolidates the original client request, "
            "clarification responses, project requirements, visual "
            "preview and review information into one structured "
            "project reference."
        )

        doc.build(story)

        pdf_buffer.seek(0)

        filename = f"BriefReady_Project_{project_id}.pdf"

        return send_file(
            pdf_buffer,
            mimetype="application/pdf",
            as_attachment=True,
            download_name=filename
        )

    except Exception as e:
        connection.rollback()
        print("PDF Export Error:", str(e))

        return jsonify({
            "error": "Unable to generate project PDF."
        }), 500

    finally:
        connection.close()

# ---------------------------------
# USER FEEDBACK API
# ---------------------------------

@app.route("/api/feedback", methods=["POST"])
@limiter.limit("5 per hour")
def submit_feedback():

    data = request.get_json(silent=True) or {}

    name = str(data.get("name", "")).strip()
    role = str(data.get("role", "")).strip()
    message = str(data.get("message", "")).strip()
    rating = data.get("rating")

    if not name or not role or not message or rating is None:
        return jsonify({
            "status": "error",
            "message": "All fields are required."
        }), 400

    if len(name) > 80 or len(role) > 80 or len(message) > 1000:
        return jsonify({
            "status": "error",
            "message": "Input length exceeded."
        }), 400

    try:
        rating = int(rating)
    except (ValueError, TypeError):
        return jsonify({
            "status": "error",
            "message": "Invalid rating."
        }), 400

    if rating < 1 or rating > 5:
        return jsonify({
            "status": "error",
            "message": "Rating must be between 1 and 5."
        }), 400

    connection = get_db_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            INSERT INTO feedback (
                name, role, rating, message, status, created_at
            )
            VALUES (%s, %s, %s, %s, %s, %s)
            RETURNING id
        """, (
            name,
            role,
            rating,
            message,
            "approved",
            datetime.now(timezone.utc).isoformat()
        ))

        feedback = cursor.fetchone()
        connection.commit()

        return jsonify({
            "status": "success",
            "message": "Thank you for your feedback!",
            "feedback_id": feedback["id"]
        }), 201

    except Exception:
        connection.rollback()
        app.logger.exception("Feedback submission failed.")

        return jsonify({
            "status": "error",
            "message": "Unable to submit feedback right now."
        }), 500

    finally:
        connection.close()


@app.route("/api/feedback", methods=["GET"])
def get_approved_feedback():

    connection = get_db_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT id, name, role, rating, message, created_at
            FROM feedback
            WHERE status = 'approved'
            ORDER BY created_at DESC
            LIMIT 20
        """)

        reviews = cursor.fetchall()

        return jsonify({
            "status": "success",
            "reviews": reviews
        }), 200

    finally:
        connection.close()
if __name__ == "__main__":
    print("Starting BriefReady server...")
    app.run(debug=True, use_reloader=False, port=5055)