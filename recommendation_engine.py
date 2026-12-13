
import csv
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


BASE_DIR = Path(__file__).resolve().parent
CAREER_FILE = BASE_DIR / "data" / "careers.csv"

# Recommendation weights
SKILL_WEIGHT = 0.40
INTEREST_WEIGHT = 0.30
SIMILARITY_WEIGHT = 0.30


def load_careers():
    careers = []

    with CAREER_FILE.open("r", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)

        for row in reader:
            careers.append(row)

    return careers


def clean_items(items):
    return {
        str(item).strip().lower()
        for item in items
        if str(item).strip()
    }


def split_items(value):
    return clean_items(value.split("|"))


def recommend_careers(student_skills, student_interests):

    careers = load_careers()

    student_skills = clean_items(student_skills)
    student_interests = clean_items(student_interests)

    student_profile = " ".join(
        sorted(student_skills) + sorted(student_interests)
    )

    career_profiles = []

    for career in careers:
        profile = (
            career["role"] + " " +
            career["description"] + " " +
            career["skills"].replace("|", " ") + " " +
            career["interests"].replace("|", " ")
        )

        career_profiles.append(profile)

    documents = [student_profile] + career_profiles

    vectorizer = TfidfVectorizer()
    vectors = vectorizer.fit_transform(documents)

    similarity_scores = cosine_similarity(
        vectors[0:1],
        vectors[1:]
    )[0]

    results = []

    for career, similarity in zip(careers, similarity_scores):

        required_skills = split_items(career["skills"])
        required_interests = split_items(career["interests"])

        # Skill matching
        matched = required_skills.intersection(student_skills)
        missing = required_skills - matched

        skill_score = (
            len(matched) / len(required_skills) * 100
            if required_skills else 0
        )

        # Interest matching
        matched_interests = required_interests.intersection(
            student_interests
        )

        interest_score = (
            len(matched_interests) / len(required_interests) * 100
            if required_interests else 0
        )

        # TF-IDF similarity
        similarity_score = float(similarity) * 100

        # Combined recommendation score
        final_score = (
            skill_score * SKILL_WEIGHT +
            interest_score * INTEREST_WEIGHT +
            similarity_score * SIMILARITY_WEIGHT
        )

        results.append({
            "name": career["role"],
            "description": career["description"],
            "score": round(final_score),
            "skill_match": round(skill_score),
            "interest_match": round(interest_score),
            "similarity": round(similarity_score),
            "matched": sorted(matched),
            "missing": sorted(missing),
            "roadmap": [
                step.strip()
                for step in career["roadmap"].split("|")
                if step.strip()
            ]
        })

    return sorted(
        results,
        key=lambda item: item["score"],
        reverse=True
    )
