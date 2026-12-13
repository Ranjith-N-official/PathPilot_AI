
from recommendation_engine import recommend_careers

skills = ["python", "sql", "statistics"]

interests = [
    "data",
    "artificial intelligence",
    "research"
]

results = recommend_careers(skills, interests)

for career in results:
    print("\nCareer:", career["name"])
    print("Similarity:", career["score"])
    print("Matched skills:", career["matched"])
    print("Missing skills:", career["missing"])
