from flask import Flask, jsonify, request, send_file
from flask_cors import CORS
import os
import json
import re
import base64
import sqlite3
import secrets
import time

from datetime import datetime, timezone
from dotenv import load_dotenv
from google import genai

from vague_terms import VAGUE_TERMS
from database import init_db, get_db_connection

from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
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
CORS(app)

limiter = Limiter(
    get_remote_address,
    app=app,
    default_limits=["200 per day", "50 per hour"]
)

# Initialize SQLite database
init_db()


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
                id,
                project_name,
                client_request,
                analysis_json
            FROM projects
            WHERE client_token = ?
            """,
            (token,)
        ).fetchone()

        if not project:
            return jsonify({
                "status": "error",
                "message": "Invalid or expired client link."
            }), 404

        analysis = json.loads(project["analysis_json"])

        return jsonify({
            "status": "success",
            "project": {
                "id": project["id"],
                "project_name": project["project_name"],
                "client_request": project["client_request"],
                "clarification_questions": analysis.get(
                    "clarification_questions", []
                )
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
            "SELECT id FROM projects WHERE client_token = ?",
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
            VALUES (?, ?, ?)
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

    connection = get_db_connection()

    try:
        project = connection.execute(
            """
            SELECT id, project_name
            FROM projects
            WHERE id = ?
            """,
            (project_id,)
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
            WHERE project_id = ?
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

    connection = get_db_connection()

    try:
        project = connection.execute(
            """
            SELECT id, project_name, client_request,
       analysis_json, client_token, created_at
FROM projects
            WHERE id = ?
            """,
            (project_id,)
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
            WHERE project_id = ?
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
            WHERE project_id = ?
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
            WHERE project_id = ?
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

    connection = get_db_connection()

    try:
        projects = connection.execute("""
            SELECT
                id,
                project_name,
                client_request,
                created_at,
                analysis_json
            FROM projects
            ORDER BY id DESC
        """).fetchall()

        project_list = []

        for project in projects:

            response = connection.execute("""
                SELECT answers_json, submitted_at
                FROM client_responses
                WHERE project_id = ?
                ORDER BY id DESC
                LIMIT 1
            """, (project["id"],)).fetchone()

            answers = {}
            submitted_at = None

            if response:
                answers = json.loads(response["answers_json"])
                submitted_at = response["submitted_at"]

            analysis = json.loads(
                project["analysis_json"] or "{}"
            )

            # IMPORTANT: This must be inside the for loop
            project_list.append({
                "id": project["id"],
                "project_name": project["project_name"],
                "created_at": project["created_at"],
                "has_response": response is not None,
                "answers": answers,
                "clarification_questions": analysis.get(
                    "clarification_questions", []
                ),
                "submitted_at": submitted_at
            })

        return jsonify({
            "status": "success",
            "projects": project_list
        })

    except Exception as e:

        print("Dashboard Error:", str(e))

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

    try:
        data = request.get_json()

        if not data:
            return jsonify({
                "status": "error",
                "message": "No project data received."
            }), 400

        # Receive project information
        request_id = data.get("requestId", "").strip()
        project_name = data.get("projectName", "").strip()
        client_request = data.get("clientRequest", "").strip()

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
                "SELECT * FROM projects WHERE request_id = ?",
                (request_id,)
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
                """).fetchall()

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

        # Save project and analysis in SQLite
        connection = get_db_connection()

        try:
            cursor = connection.cursor()

            cursor.execute("""
                INSERT INTO projects (
                    project_name,
                    client_request,
                    analysis_json,
                    client_token,
                    request_id,
                    created_at
                )
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                project_name,
                client_request,
                json.dumps(result),
                client_token,
                request_id,
                datetime.now(timezone.utc).isoformat()
            ))

            project_id = cursor.lastrowid

            connection.commit()

        except sqlite3.IntegrityError:

            # Handle duplicate request ID
            connection.rollback()

            existing_project = connection.execute(
                "SELECT * FROM projects WHERE request_id = ?",
                (request_id,)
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
        # Fetch project and latest client response
        connection = get_db_connection()

        try:
            project = connection.execute(
                "SELECT * FROM projects WHERE id = ?",
                (project_id,)
            ).fetchone()

            if not project:
                return jsonify({
                    "status": "error",
                    "message": "Project not found."
                }), 404

            latest_response = connection.execute("""
                SELECT * FROM client_responses
                WHERE project_id = ?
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
                "SELECT id FROM project_briefs WHERE project_id = ?",
                (project_id,)
            ).fetchone()

            if existing_brief:

                connection.execute("""
                    UPDATE project_briefs
                    SET brief_json = ?,
                        status = ?,
                        updated_at = ?
                    WHERE project_id = ?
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
                    VALUES (?, ?, ?, ?, ?)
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

        connection = get_db_connection()

        try:
            project = connection.execute(
                "SELECT id FROM projects WHERE id = ?",
                (project_id,)
            ).fetchone()

            if not project:
                return jsonify({
                    "status": "error",
                    "message": "Project not found."
                }), 404

            existing_brief = connection.execute(
                "SELECT id FROM project_briefs WHERE project_id = ?",
                (project_id,)
            ).fetchone()

            if not existing_brief:
                return jsonify({
                    "status": "error",
                    "message": "Generate a brief before saving."
                }), 404

            connection.execute("""
                UPDATE project_briefs
                SET brief_json = ?,
                    status = ?,
                    updated_at = ?
                WHERE project_id = ?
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
    connection = get_db_connection()

    try:
        project = connection.execute(
            "SELECT id, project_name FROM projects WHERE id = ?",
            (project_id,)
        ).fetchone()

        if not project:
            return jsonify({"error": "Project not found"}), 404

        brief = connection.execute(
            "SELECT brief_json, status FROM project_briefs WHERE project_id = ?",
            (project_id,)
        ).fetchone()

        if not brief:
            return jsonify({"error": "Please generate a project brief first"}), 400

        if brief["status"] != "finalized":
            return jsonify({"error": "Please finalize the brief before generating preview"}), 400

        brief_data = json.loads(brief["brief_json"])

        preview_data = {
            "project_name": project["project_name"],
            "project_overview": brief_data.get("project_overview", ""),
            "pages_or_sections": brief_data.get("pages_or_sections", []),
            "features": brief_data.get("features", []),
            "design_requirements": brief_data.get("design_requirements", []),
            "content_requirements": brief_data.get("content_requirements", []),
            "deadline": brief_data.get("deadline", "Not specified"),
            "pending_clarifications": brief_data.get("pending_clarifications", [])
        }

        preview_token = secrets.token_urlsafe(32)

        connection.execute(
            """
            INSERT INTO project_previews
            (project_id, preview_token, preview_json, approval_status, created_at)
            VALUES (?, ?, ?, 'pending', ?)
            ON CONFLICT(project_id) DO UPDATE SET
                preview_token = excluded.preview_token,
                preview_json = excluded.preview_json,
                approval_status = 'pending',
                client_feedback = NULL,
                created_at = excluded.created_at,
                reviewed_at = NULL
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
            WHERE pp.preview_token = ?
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
            WHERE preview_token = ?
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
            SET approval_status = ?,
                client_feedback = ?,
                reviewed_at = ?
            WHERE preview_token = ?
            """,
            (status, feedback, reviewed_at, token)
        )

        connection.commit()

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

    connection = get_db_connection()

    try:
        # Check whether project exists
        project = connection.execute(
            "SELECT id FROM projects WHERE id = ?",
            (project_id,)
        ).fetchone()

        if not project:
            return jsonify({
                "status": "error",
                "message": "Project not found."
            }), 404

        # Start transaction
        connection.execute("BEGIN")

        # Delete client responses
        connection.execute(
            "DELETE FROM client_responses WHERE project_id = ?",
            (project_id,)
        )

        # Delete generated project brief
        connection.execute(
            "DELETE FROM project_briefs WHERE project_id = ?",
            (project_id,)
        )

        # Delete visual preview if its table exists
        preview_table = connection.execute("""
            SELECT name FROM sqlite_master
            WHERE type = 'table'
            AND name = 'project_previews'
        """).fetchone()

        if preview_table:
            connection.execute(
                "DELETE FROM project_previews WHERE project_id = ?",
                (project_id,)
            )

        # Finally delete the project
        connection.execute(
            "DELETE FROM projects WHERE id = ?",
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
            WHERE id = ?
            """,
            (project_id,)
        ).fetchone()

        if not project:
            return jsonify({"error": "Project not found"}), 404

        # Fetch finalized brief
        brief = connection.execute(
            """
            SELECT brief_json, status
            FROM project_briefs
            WHERE project_id = ?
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
            WHERE project_id = ? AND preview_token = ?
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

        styles = getSampleStyleSheet()

        title_style = ParagraphStyle(
            "CustomTitle",
            parent=styles["Title"],
            alignment=TA_CENTER,
            fontSize=24,
            textColor=colors.HexColor("#173f35"),
            spaceAfter=20
        )

        heading_style = ParagraphStyle(
            "CustomHeading",
            parent=styles["Heading2"],
            textColor=colors.HexColor("#173f35"),
            spaceBefore=15,
            spaceAfter=8
        )

        body_style = styles["BodyText"]

        story = []

        def add_text(value, style=body_style):
            from xml.sax.saxutils import escape

            if value is None:
                value = "Not specified"

            story.append(
                Paragraph(escape(str(value)), style)
            )
            story.append(Spacer(1, 7))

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

        # Cover page
        story.append(Spacer(1, 100))

        story.append(
            Paragraph("BriefReady", title_style)
        )

        story.append(
            Paragraph(
                "PROJECT PROPOSAL & REQUIREMENTS DOCUMENT",
                styles["Heading2"]
            )
        )

        story.append(Spacer(1, 30))

        add_text("Project Name: " + project["project_name"])
        add_text(
            "Generated Date: " +
            datetime.now().strftime("%d %B %Y")
        )
        add_text("Project Status: Finalized")

        story.append(PageBreak())

        # Project overview
        add_section(
            "1. Project Overview",
            brief_data.get("project_overview")
        )

        # Website structure
        add_section(
            "2. Website Structure",
            brief_data.get("pages_or_sections", [])
        )

        # Functional requirements
        add_section(
            "3. Functional Requirements",
            brief_data.get("features", [])
        )

        # Design requirements
        add_section(
            "4. Design Requirements",
            brief_data.get("design_requirements", [])
        )

        # Content requirements
        add_section(
            "5. Content Requirements",
            brief_data.get("content_requirements", [])
        )

        # Technical requirements
        add_section(
            "6. Technical Requirements",
            brief_data.get("technical_requirements", [])
        )

        # Deadline
        add_section(
            "7. Proposed Deadline",
            brief_data.get("deadline", "Not specified")
        )

        # Visual preview screenshot
        story.append(
            Paragraph("8. Visual Website Preview", heading_style)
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
                    height=7.5 * inch,
                    kind="proportional"
                )

                story.append(preview_image)
                story.append(Spacer(1, 12))

            except Exception:
                add_text("Preview screenshot could not be processed.")

        else:
            add_text("Preview screenshot was not provided.")

        # Clickable preview link
        story.append(
            Paragraph("9. Interactive Preview Link", heading_style)
        )

        if preview_url.startswith(("http://", "https://")):
            from xml.sax.saxutils import escape

            safe_url = escape(preview_url, {'"': "&quot;"})

            story.append(
                Paragraph(
                    f'<link href="{safe_url}" color="blue">'
                    'Click here to open the interactive website preview'
                    '</link>',
                    body_style
                )
            )
        else:
            add_text("Preview link not available.")

        # Deliverables
        add_section(
            "10. Deliverables Checklist",
            brief_data.get("deliverables", [])
        )

        # Pending clarifications
        add_section(
            "11. Pending Clarifications",
            brief_data.get("pending_clarifications", [])
        )

        # Client review
        story.append(
            Paragraph("12. Client Review & Approval", heading_style)
        )

        add_text(
            "Review Status: " +
            str(preview_record["approval_status"])
        )

        add_text(
            "Client Feedback: " +
            str(
                preview_record["client_feedback"]
                or "No feedback provided"
            )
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
if __name__ == "__main__":
    print("Starting BriefReady server...")
    app.run(debug=True, port=5000)