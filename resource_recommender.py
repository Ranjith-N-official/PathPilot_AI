
import csv
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
RESOURCE_FILE = BASE_DIR / "data" / "resources.csv"


def recommend_resources(missing_skills):
    recommendations = []

    with RESOURCE_FILE.open("r", encoding="utf-8") as file:
        resources = csv.DictReader(file)

        for resource in resources:
            if resource["skill"].strip().lower() in missing_skills:
                recommendations.append(resource)

    return recommendations