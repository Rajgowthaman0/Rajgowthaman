"""
StudyMate AI — Backend Server
An AI-powered PDF-based Q&A system for students.

Features:
  - PDF upload with text extraction (pdfplumber)
  - AI-powered Q&A using Hugging Face Inference API
  - Session-based user isolation
  - Proper error handling and input validation

Author: Rajgowthaman
"""

import os
import uuid
import textwrap
from datetime import datetime

from flask import Flask, request, jsonify, session
from flask_cors import CORS
from dotenv import load_dotenv

# ---------------------------------------------------------------------------
# Load environment variables from .env file
# ---------------------------------------------------------------------------
load_dotenv()

# ---------------------------------------------------------------------------
# Flask App Configuration
# ---------------------------------------------------------------------------
app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", uuid.uuid4().hex)
CORS(app, supports_credentials=True)

# ---------------------------------------------------------------------------
# Hugging Face Configuration
# ---------------------------------------------------------------------------
HF_TOKEN = os.environ.get("HUGGINGFACE_API_KEY", "")
MODEL_NAME = os.environ.get("HF_MODEL", "mistralai/Mistral-7B-Instruct-v0.2")
client = None

if HF_TOKEN:
    try:
        from huggingface_hub import InferenceClient
        client = InferenceClient(model=MODEL_NAME, token=HF_TOKEN)
        print(f"✅ Hugging Face client initialized with model: {MODEL_NAME}")
    except Exception as e:
        print(f"⚠️  Error initializing Hugging Face client: {e}")
else:
    print("⚠️  No HUGGINGFACE_API_KEY set. AI Q&A will use demo mode.")
    print("   Create a .env file with: HUGGINGFACE_API_KEY=hf_your_key_here")

# ---------------------------------------------------------------------------
# In-memory document store (keyed by session ID)
# In production, replace with a database.
# ---------------------------------------------------------------------------
document_store = {}

# Maximum document size: 50,000 characters (~25 pages)
MAX_DOCUMENT_LENGTH = 50_000
MAX_QUESTION_LENGTH = 500
UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), "uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


def get_session_id():
    """Get or create a session ID for the current user."""
    if "user_id" not in session:
        session["user_id"] = str(uuid.uuid4())
    return session["user_id"]


# ===========================================================================
# API Routes
# ===========================================================================

@app.route("/api/health", methods=["GET"])
def health_check():
    """Health check endpoint."""
    return jsonify({
        "status": "ok",
        "ai_available": client is not None,
        "model": MODEL_NAME if client else None,
        "timestamp": datetime.now().isoformat(),
    })


@app.route("/api/upload", methods=["POST"])
def upload_document():
    """
    Upload a PDF file or raw text for Q&A.
    Accepts either:
      - A PDF file (multipart/form-data with key 'file')
      - Raw text (JSON with key 'text')
    """
    user_id = get_session_id()

    # --- Handle PDF file upload ---
    if "file" in request.files:
        file = request.files["file"]
        if not file.filename:
            return jsonify({"status": "error", "message": "No file selected."}), 400

        if not file.filename.lower().endswith(".pdf"):
            return jsonify({"status": "error", "message": "Only PDF files are supported."}), 400

        try:
            import pdfplumber

            # Save temporarily
            filepath = os.path.join(UPLOAD_FOLDER, f"{user_id}_{file.filename}")
            file.save(filepath)

            # Extract text
            text_parts = []
            with pdfplumber.open(filepath) as pdf:
                for i, page in enumerate(pdf.pages):
                    page_text = page.extract_text()
                    if page_text:
                        text_parts.append(f"--- Page {i + 1} ---\n{page_text}")

            extracted_text = "\n\n".join(text_parts)

            # Clean up the uploaded file
            try:
                os.remove(filepath)
            except OSError:
                pass

            if not extracted_text.strip():
                return jsonify({
                    "status": "error",
                    "message": "Could not extract text from this PDF. It may be scanned/image-based."
                }), 400

            # Truncate if too long
            if len(extracted_text) > MAX_DOCUMENT_LENGTH:
                extracted_text = extracted_text[:MAX_DOCUMENT_LENGTH]

            document_store[user_id] = {
                "text": extracted_text,
                "filename": file.filename,
                "pages": len(text_parts),
                "uploaded_at": datetime.now().isoformat(),
            }

            return jsonify({
                "status": "success",
                "message": f"PDF '{file.filename}' uploaded successfully.",
                "pages": len(text_parts),
                "characters": len(extracted_text),
                "preview": extracted_text[:500] + "..." if len(extracted_text) > 500 else extracted_text,
            })

        except ImportError:
            return jsonify({
                "status": "error",
                "message": "pdfplumber not installed. Run: pip install pdfplumber"
            }), 500
        except Exception as e:
            return jsonify({"status": "error", "message": f"PDF processing error: {str(e)}"}), 500

    # --- Handle raw text upload ---
    data = request.get_json(silent=True)
    if data and "text" in data:
        text = data["text"].strip()
        if not text:
            return jsonify({"status": "error", "message": "Empty text provided."}), 400

        if len(text) > MAX_DOCUMENT_LENGTH:
            text = text[:MAX_DOCUMENT_LENGTH]

        document_store[user_id] = {
            "text": text,
            "filename": "Pasted text",
            "pages": 1,
            "uploaded_at": datetime.now().isoformat(),
        }

        return jsonify({
            "status": "success",
            "message": "Text uploaded successfully.",
            "characters": len(text),
            "preview": text[:500] + "..." if len(text) > 500 else text,
        })

    return jsonify({"status": "error", "message": "No file or text data provided."}), 400


@app.route("/api/ask", methods=["POST"])
def ask_question():
    """
    Answer a question based on the uploaded document using the LLM.
    """
    user_id = get_session_id()
    data = request.get_json(silent=True)

    if not data or "question" not in data:
        return jsonify({"answer": "Please provide a question."}), 400

    question = data["question"].strip()
    if not question:
        return jsonify({"answer": "Please enter a question."})

    if len(question) > MAX_QUESTION_LENGTH:
        return jsonify({"answer": f"Question is too long. Maximum {MAX_QUESTION_LENGTH} characters."}), 400

    # Check for uploaded document
    doc = document_store.get(user_id)
    if not doc:
        return jsonify({"answer": "📄 Please upload a PDF document first before asking questions."})

    document_text = doc["text"]

    # --- Use AI model if available ---
    if client:
        try:
            # Truncate document for prompt context window
            context = document_text[:8000]

            prompt = textwrap.dedent(f"""\
                <s>[INST] You are StudyMate, an intelligent study assistant. Answer the user's question
                based ONLY on the following document text. Be concise, accurate, and helpful.
                If the answer is not found in the document, say so clearly.

                DOCUMENT:
                {context}

                QUESTION: {question} [/INST]""")

            print(f"🤖 Generating answer for user '{user_id[:8]}...'")
            response = client.text_generation(prompt, max_new_tokens=512, temperature=0.3)

            return jsonify({
                "answer": response.strip(),
                "source": doc["filename"],
                "model": MODEL_NAME,
            })

        except Exception as e:
            print(f"❌ AI error: {e}")
            return jsonify({
                "answer": f"AI service error: {str(e)}. Please try again.",
                "source": doc["filename"],
            }), 503

    # --- Demo mode (no API key) ---
    word_count = len(document_text.split())
    return jsonify({
        "answer": (
            f"🔑 **Demo Mode** — No Hugging Face API key configured.\n\n"
            f"Your document '{doc['filename']}' has been uploaded successfully "
            f"({doc['pages']} pages, {word_count:,} words).\n\n"
            f"To enable AI-powered answers, add your API key to the `.env` file:\n"
            f"`HUGGINGFACE_API_KEY=hf_your_key_here`\n\n"
            f"Your question was: *\"{question}\"*"
        ),
        "source": doc["filename"],
        "model": "demo",
    })


@app.route("/api/document", methods=["GET"])
def get_document_info():
    """Get information about the currently uploaded document."""
    user_id = get_session_id()
    doc = document_store.get(user_id)

    if not doc:
        return jsonify({"uploaded": False})

    return jsonify({
        "uploaded": True,
        "filename": doc["filename"],
        "pages": doc["pages"],
        "characters": len(doc["text"]),
        "words": len(doc["text"].split()),
        "uploaded_at": doc["uploaded_at"],
        "preview": doc["text"][:300] + "..." if len(doc["text"]) > 300 else doc["text"],
    })


@app.route("/api/clear", methods=["POST"])
def clear_document():
    """Clear the uploaded document for the current session."""
    user_id = get_session_id()
    if user_id in document_store:
        del document_store[user_id]
    return jsonify({"status": "success", "message": "Document cleared."})


# ===========================================================================
# Entry Point
# ===========================================================================

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    debug = os.environ.get("FLASK_DEBUG", "true").lower() == "true"

    print(f"\n{'='*60}")
    print(f"  📚 StudyMate AI — PDF Q&A Server")
    print(f"  🌐 Running at http://127.0.0.1:{port}")
    print(f"  🤖 AI Model: {MODEL_NAME if client else 'Demo mode (no API key)'}")
    print(f"{'='*60}\n")

    app.run(host="0.0.0.0", port=port, debug=debug)