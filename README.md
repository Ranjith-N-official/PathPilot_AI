# PathPilot AI – Starter MVP

A beginner-friendly Flask prototype for career recommendations, skill-gap analysis and learning roadmaps.

## 1. Requirements
- Python 3.10 or newer
- VS Code (recommended)
- Internet connection only to install Flask

## 2. Open the project
Extract the ZIP file, then open the `PathPilot_AI` folder in VS Code.

## 3. Create a virtual environment

### macOS / Linux
```bash
python3 -m venv venv
source venv/bin/activate
```

### Windows
```powershell
py -m venv venv
venv\Scripts\activate
```

## 4. Install Flask
```bash
pip install -r requirements.txt
```

## 5. Run the application

### macOS / Linux
```bash
python3 app.py
```

### Windows
```powershell
python app.py
```

Open this address in your browser:
http://127.0.0.1:5000

## 6. Try sample input
Skills:
`python, sql, statistics`

Interests:
`data, artificial intelligence, research`

## Project structure
```text
PathPilot_AI/
├── app.py
├── requirements.txt
├── README.md
├── data/
│   └── careers.csv
├── templates/
│   └── index.html
└── static/
    └── style.css
```

## Important prototype limitations
- The current recommender uses transparent rule-based scoring, not a trained ML model.
- Career data is a small illustrative sample and should be reviewed and expanded.
- Match percentages are heuristic scores, not probabilities of employment or admission.
- User profiles are not saved in this starter version.
- Do not enter sensitive personal information.
