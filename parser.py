"""
Resume Parser – Extracts structured fields from resume PDF text.
Uses pdfplumber for text extraction and regex/keyword heuristics
for section-based field extraction. spaCy is optional for enhanced
name detection.
"""

import re
import pdfplumber
from dateutil import parser as date_parser
from datetime import date

# Try to load spaCy (optional)
try:
    import spacy
    nlp = spacy.load("en_core_web_sm")
except Exception:
    nlp = None


# ──────────────────────── regex patterns ────────────────────────

_EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}")
_PHONE_RE = re.compile(
    r"(?:\+?\d{1,3}[\s\-]?)?"
    r"(?:\(?\d{2,5}\)?[\s\-]?)?"
    r"\d{3,5}[\s\-]?\d{3,5}"
)
_LINKEDIN_RE = re.compile(
    r"(?:https?://)?(?:www\.)?linkedin\.com/in/[\w\-]+/?", re.IGNORECASE
)
_DOB_RE = re.compile(
    r"(?:date\s*of\s*birth|d\.?o\.?b\.?|dob|birth\s*date)"
    r"\s*[:\-]?\s*"
    r"(\d{1,2}[\s/\-\.]\w{3,9}[\s/\-\.]\d{2,4}"
    r"|\d{1,2}[\s/\-\.]\d{1,2}[\s/\-\.]\d{2,4}"
    r"|\w{3,9}\s+\d{1,2},?\s*\d{4})",
    re.IGNORECASE,
)
_AGE_RE = re.compile(r"(?:age)\s*[:\-]?\s*(\d{1,3})", re.IGNORECASE)
_NATIONALITY_RE = re.compile(
    r"(?:nationality|citizenship)\s*[:\-]?\s*([A-Za-z ]+)", re.IGNORECASE
)
_ADDRESS_RE = re.compile(
    r"(?:address|location|residence)\s*[:\-]?\s*(.+?)(?:\n|$)", re.IGNORECASE
)

# ──────────────────────── section headings ────────────────────────

_SECTION_HEADINGS = {
    "education": r"(?:education|academic|qualification|degree)",
    "skills": r"(?:skills|technical\s*skills|core\s*competenc|proficienc)",
    "projects": r"(?:projects|project\s*work|academic\s*project)",
    "certifications": r"(?:certif|accreditation|license|credential)",
    "interests": r"(?:interests?|areas?\s*of\s*interest)",
    "hobbies": r"(?:hobbies|hobby|extracurricular|activities)",
    "languages": r"(?:languages?\s*known|languages?|linguistic)",
    "experience": r"(?:experience|employment|work\s*history|professional)",
    "summary": r"(?:summary|objective|profile|about\s*me)",
    "address_section": r"(?:address|contact\s*info|personal\s*info|personal\s*detail)",
}


# ──────────────────────── helpers ────────────────────────

def _extract_text(pdf_path: str) -> str:
    """Extract all text from a PDF using pdfplumber."""
    full_text = []
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            text = page.extract_text()
            if text:
                full_text.append(text)
    return "\n".join(full_text)


def _find_sections(text: str) -> dict:
    """Split the resume text into sections based on common heading patterns."""
    heading_patterns = []
    for name, pattern in _SECTION_HEADINGS.items():
        heading_patterns.append(f"(?P<{name}>{pattern})")

    combined = "|".join(heading_patterns)
    heading_re = re.compile(
        r"^\s*(?:" + combined + r")\s*[:\-]?\s*$",
        re.IGNORECASE | re.MULTILINE,
    )

    matches = list(heading_re.finditer(text))
    sections = {}

    for i, m in enumerate(matches):
        section_name = None
        for name in _SECTION_HEADINGS:
            if m.group(name):
                section_name = name
                break
        if section_name is None:
            continue

        start = m.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        sections[section_name] = text[start:end].strip()

    return sections


def _extract_name(text: str) -> str:
    """
    Extract candidate name.
    Uses spaCy PERSON entity if available, otherwise heuristic on first lines.
    """
    first_lines = "\n".join(text.split("\n")[:5])

    # Try spaCy first
    if nlp:
        doc = nlp(first_lines)
        for ent in doc.ents:
            if ent.label_ == "PERSON":
                name = ent.text.strip()
                if len(name) > 2 and not _EMAIL_RE.match(name):
                    return name

    # Fallback: first non-empty line that looks like a name (alphabetic only)
    for line in text.split("\n")[:5]:
        line = line.strip()
        if not line:
            continue
        # Skip lines with email or phone
        if _EMAIL_RE.search(line) or _PHONE_RE.search(line):
            continue
        # Skip lines with URLs
        if "http" in line.lower() or "www." in line.lower():
            continue
        # Looks like a name: mostly alpha, possibly with dots/hyphens
        if re.match(r"^[A-Za-z.\s\-']+$", line) and 2 < len(line) < 60:
            return line.strip()

    return ""


def _extract_dob(text: str) -> str:
    """Extract date of birth."""
    m = _DOB_RE.search(text)
    if m:
        raw = m.group(1).strip()
        try:
            parsed = date_parser.parse(raw, dayfirst=True)
            return parsed.strftime("%d/%m/%Y")
        except (ValueError, OverflowError):
            return raw
    return ""


def _calculate_age(dob_str: str) -> str:
    """Calculate age from DOB string."""
    if not dob_str:
        return ""
    try:
        dob = date_parser.parse(dob_str, dayfirst=True)
        today = date.today()
        age = today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))
        return str(age)
    except (ValueError, OverflowError):
        return ""


def _clean_section_text(text: str) -> str:
    """Clean up a section: collapse whitespace, remove bullet chars."""
    if not text:
        return ""
    text = re.sub(r"[•●■▪►▸‣⁃·]", "", text)
    text = re.sub(r"[ \t]+", " ", text)
    lines = [l.strip() for l in text.split("\n") if l.strip()]
    return "; ".join(lines)


# ──────────────────────── main parser ────────────────────────

FIELDS = [
    "Name", "Age", "Email", "Contact Number", "LinkedIn ID",
    "Date of Birth", "Address", "Nationality", "Education",
    "Skills", "Projects", "Certifications", "Interests",
    "Hobbies", "Languages Known",
]


def parse_resume(pdf_path: str) -> dict:
    """
    Parse a resume PDF and return a dict with the 15 target fields.
    """
    text = _extract_text(pdf_path)
    if not text.strip():
        return {field: "" for field in FIELDS}

    sections = _find_sections(text)

    # --- Direct regex extractions ---
    email_match = _EMAIL_RE.search(text)
    email = email_match.group(0) if email_match else ""

    phones = _PHONE_RE.findall(text)
    phone = ""
    for p in phones:
        digits = re.sub(r"\D", "", p)
        if 7 <= len(digits) <= 15:
            phone = p.strip()
            break

    linkedin_match = _LINKEDIN_RE.search(text)
    linkedin = linkedin_match.group(0) if linkedin_match else ""

    dob = _extract_dob(text)

    age_match = _AGE_RE.search(text)
    age = age_match.group(1) if age_match else _calculate_age(dob)

    nationality_match = _NATIONALITY_RE.search(text)
    nationality = nationality_match.group(1).strip() if nationality_match else ""

    # Address – try section first, then regex
    address = ""
    if "address_section" in sections:
        address = _clean_section_text(sections["address_section"])
    else:
        addr_match = _ADDRESS_RE.search(text)
        if addr_match:
            address = addr_match.group(1).strip()

    name = _extract_name(text)

    # --- Section-based extractions ---
    education = _clean_section_text(sections.get("education", ""))
    skills = _clean_section_text(sections.get("skills", ""))
    projects = _clean_section_text(sections.get("projects", ""))
    certifications = _clean_section_text(sections.get("certifications", ""))
    interests = _clean_section_text(sections.get("interests", ""))
    hobbies = _clean_section_text(sections.get("hobbies", ""))
    languages = _clean_section_text(sections.get("languages", ""))

    return {
        "Name": name,
        "Age": age,
        "Email": email,
        "Contact Number": phone,
        "LinkedIn ID": linkedin,
        "Date of Birth": dob,
        "Address": address,
        "Nationality": nationality,
        "Education": education,
        "Skills": skills,
        "Projects": projects,
        "Certifications": certifications,
        "Interests": interests,
        "Hobbies": hobbies,
        "Languages Known": languages,
    }
