from flask import Flask, request, jsonify, send_file
from werkzeug.utils import secure_filename
import io
from PyPDF2 import PdfReader
import docx
import tempfile
import os
from fpdf import FPDF

app = Flask(__name__)

# ---------- Helpers ----------
ALLOWED_EXTENSIONS = {'pdf', 'docx', 'txt'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def read_file(file):
    ext = file.filename.rsplit('.',1)[1].lower()
    if ext == 'txt':
        return file.read().decode('utf-8')
    elif ext == 'pdf':
        reader = PdfReader(file)
        text = ""
        for page in reader.pages:
            text += page.extract_text() + "\n"
        return text
    elif ext == 'docx':
        doc = docx.Document(file)
        return "\n".join([p.text for p in doc.paragraphs])
    return ""

def find_conflicts(docs_texts):
    """
    Very simple mock conflict detector:
    Finds lines that contain 'before' and 'after' contradictions.
    """
    conflicts = []
    for i in range(len(docs_texts)):
        for j in range(i+1, len(docs_texts)):
            lines_i = docs_texts[i].splitlines()
            lines_j = docs_texts[j].splitlines()
            for l1 in lines_i:
                for l2 in lines_j:
                    if "before" in l1.lower() and "after" in l2.lower():
                        conflicts.append({
                            "doc1": l1,
                            "doc2": l2,
                            "suggestion": "Clarify the timing to avoid contradictions"
                        })
    return conflicts

# ---------- Routes ----------
@app.route("/check", methods=["POST"])
def check_docs():
    files = []
    for key in request.files:
        file = request.files[key]
        if file and allowed_file(file.filename):
            files.append(file)
    if len(files) < 2:
        return jsonify({"error": "Upload at least 2 files"}), 400
    
    docs_texts = [read_file(f) for f in files]
    conflicts = find_conflicts(docs_texts)
    return jsonify({"conflicts": conflicts})

@app.route("/download", methods=["POST"])
def download_report():
    data = request.get_json()
    conflicts = data.get("conflicts", [])
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", size=12)
    pdf.cell(0, 10, "Smart Doc Checker Report", ln=True, align="C")
    pdf.ln(5)
    
    if not conflicts:
        pdf.cell(0, 10, "No conflicts detected 🎉", ln=True)
    else:
        for c in conflicts:
            pdf.multi_cell(0, 8, f"Doc A: {c['doc1']}")
            pdf.multi_cell(0, 8, f"Doc B: {c['doc2']}")
            pdf.multi_cell(0, 8, f"Suggestion: {c.get('suggestion','Clarify this rule')}")
            pdf.ln(2)
    
    mem_file = io.BytesIO()
    pdf.output(mem_file)
    mem_file.seek(0)
    return send_file(mem_file, download_name="doc_checker_report.pdf", as_attachment=True)

# ---------- Run ----------
if __name__ == "__main__":
    app.run(debug=True)
