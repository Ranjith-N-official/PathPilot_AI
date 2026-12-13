
import csv
import re
from pathlib import Path
from pypdf import PdfReader

BASE_DIR = Path(__file__).resolve().parent
CAREER_FILE = BASE_DIR / "data" / "careers.csv"


def extract_resume_text(pdf_file):
    reader = PdfReader(pdf_file)

    text = ""

    for page in reader.pages:
        text += page.extract_text() or ""

    return text.lower()


def get_known_skills():
    skills = set()

    with CAREER_FILE.open("r", encoding="utf-8") as file:
        reader = csv.DictReader(file)

        for career in reader:
            for skill in career["skills"].split("|"):
                skills.add(skill.strip().lower())

    return sorted(skills)


def analyze_resume(pdf_file):
    resume_text = extract_resume_text(pdf_file)

    if not resume_text.strip():
        raise ValueError(
            "No readable text found. This may be a scanned PDF."
        )

    known_skills = get_known_skills()

    extracted_skills = []

    for skill in known_skills:
        pattern = r"(?<!\w)" + re.escape(skill) + r"(?!\w)"

        if re.search(pattern, resume_text):
            extracted_skills.append(skill)

    results = []

    with CAREER_FILE.open("r", encoding="utf-8") as file:
        reader = csv.DictReader(file)

        for career in reader:
            required = {
                skill.strip().lower()
                for skill in career["skills"].split("|")
            }

            matched = required.intersection(extracted_skills)
            missing = required - matched

            score = round(
                len(matched) / len(required) * 100
            ) if required else 0

            results.append({
                "name": career["role"],
                "score": score,
                "matched": sorted(matched),
                "missing": sorted(missing)
            })

    results.sort(
        key=lambda item: item["score"],
        reverse=True
    )

    return extracted_skills, results
