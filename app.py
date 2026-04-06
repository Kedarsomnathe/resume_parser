"""
Resume Parser – Flask Application
Serves the web UI and provides API endpoints for PDF upload, CSV download,
and SQLite-backed resume history.
"""

import os
import csv
import uuid
from flask import Flask, request, jsonify, send_file, render_template
from flask_cors import CORS
from parser import parse_resume
from database import init_db, save_resume, get_all_resumes, delete_resume

app = Flask(__name__)
CORS(app)

UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), "uploads")
OUTPUT_FOLDER = os.path.join(os.path.dirname(__file__), "output")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(OUTPUT_FOLDER, exist_ok=True)

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # 16 MB limit

# Initialize the database on startup
init_db()


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/upload", methods=["POST"])
def upload_resume_endpoint():
    if "file" not in request.files:
        return jsonify({"error": "No file uploaded"}), 400

    file = request.files["file"]
    if file.filename == "":
        return jsonify({"error": "No file selected"}), 400

    if not file.filename.lower().endswith(".pdf"):
        return jsonify({"error": "Only PDF files are accepted"}), 400

    # Save uploaded PDF
    unique_id = uuid.uuid4().hex[:8]
    safe_name = f"{unique_id}_{file.filename}"
    pdf_path = os.path.join(UPLOAD_FOLDER, safe_name)
    file.save(pdf_path)

    try:
        # Parse the resume
        result = parse_resume(pdf_path)

        # Save to SQLite database
        row_id = save_resume(file.filename, result)

        # Write CSV
        csv_name = os.path.splitext(safe_name)[0] + "_parsed.csv"
        csv_path = os.path.join(OUTPUT_FOLDER, csv_name)

        fields = list(result.keys())
        with open(csv_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fields)
            writer.writeheader()
            writer.writerow(result)

        return jsonify({
            "success": True,
            "data": result,
            "csv_file": csv_name,
            "db_id": row_id,
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/download/<filename>")
def download_csv(filename):
    csv_path = os.path.join(OUTPUT_FOLDER, filename)
    if not os.path.exists(csv_path):
        return jsonify({"error": "File not found"}), 404
    return send_file(csv_path, as_attachment=True)


@app.route("/history")
def history():
    """Return all previously parsed resumes from the database."""
    resumes = get_all_resumes()
    return jsonify({"resumes": resumes})


@app.route("/history/export")
def export_history_csv():
    """Export all parsed resume records as a single CSV download."""
    import io
    resumes = get_all_resumes()

    csv_columns = [
        "id", "filename", "uploaded_at",
        "Name", "Age", "Email", "Contact Number", "LinkedIn ID",
        "Date of Birth", "Address", "Nationality", "Education",
        "Skills", "Projects", "Certifications", "Interests",
        "Hobbies", "Languages Known",
    ]

    # Map DB column names → friendly CSV headers
    col_map = {
        "name": "Name", "age": "Age", "email": "Email",
        "contact_number": "Contact Number", "linkedin_id": "LinkedIn ID",
        "date_of_birth": "Date of Birth", "address": "Address",
        "nationality": "Nationality", "education": "Education",
        "skills": "Skills", "projects": "Projects",
        "certifications": "Certifications", "interests": "Interests",
        "hobbies": "Hobbies", "languages_known": "Languages Known",
    }

    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=csv_columns)
    writer.writeheader()

    for r in resumes:
        row = {
            "id": r.get("id", ""),
            "filename": r.get("filename", ""),
            "uploaded_at": r.get("uploaded_at", ""),
        }
        for db_col, csv_col in col_map.items():
            row[csv_col] = r.get(db_col, "")
        writer.writerow(row)

    output.seek(0)
    from flask import Response
    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=parsed_resumes_history.csv"},
    )


@app.route("/history/<int:row_id>", methods=["DELETE"])
def delete_history(row_id):
    """Delete a resume record from the database."""
    deleted = delete_resume(row_id)
    if deleted:
        return jsonify({"success": True})
    return jsonify({"error": "Record not found"}), 404


if __name__ == "__main__":
    app.run(debug=True, port=5000)
