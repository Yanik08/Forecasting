"""Build the two quiz pages:
  quiz/code_quiz.html   from template.html and questions.py (one question per card)
  quiz/mock_exams.html  from exam_template.html and exams.py (oral format: one
                        function, questions a)-e), 15 minutes)

Each question points to a code excerpt by text, not by line number: the
excerpt starts at the first line of `file` that contains `start` and ends at
the first line from there that contains `end` (plus `plus` extra lines).
So the excerpts and their line numbers follow the code when it changes:
re-run `python3 quiz/build.py` after editing the code.
"""
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
from questions import QS  # noqa: E402
from exams import EXAMS  # noqa: E402

MAX_LINES = 75


def excerpt(file, start, end, plus):
    lines = (ROOT / file).read_text(encoding="utf-8").splitlines()
    i = next((k for k, l in enumerate(lines) if start in l), None)
    if i is None:
        sys.exit(f"{file}: start text not found: {start!r}")
    j = next((k for k in range(i, len(lines)) if end in lines[k]), None)
    if j is None:
        sys.exit(f"{file}: end text not found after line {i + 1}: {end!r}")
    j = min(j + plus, len(lines) - 1)
    if j - i + 1 > MAX_LINES:
        sys.exit(f"{file}: excerpt {i + 1}-{j + 1} is longer than {MAX_LINES} lines")
    return i + 1, j + 1, lines[i:j + 1]


data = []
counts = {}
for n, q in enumerate(QS, 1):
    if q["file"]:
        a, b, code = excerpt(q["file"], q["start"], q["end"], q["plus"])
    else:
        a, b, code = 0, 0, []
    data.append({"id": f"q{n:03d}-{q['title'][:30]}", "sec": q["sec"], "title": q["title"],
                 "file": q["file"] or "", "from": a, "to": b, "code": code,
                 "q": q["q"], "a": q["a"]})
    counts[q["sec"]] = counts.get(q["sec"], 0) + 1

template = (HERE / "template.html").read_text(encoding="utf-8")
html = template.replace("/*__DATA__*/[]", json.dumps(data, ensure_ascii=False).replace("</", "<\\/"))
(HERE / "code_quiz.html").write_text(html, encoding="utf-8")

for sec, k in counts.items():
    print(f"{k:3d}  {sec}")
print(f"{len(data):3d}  questions -> quiz/code_quiz.html")


# Mock exams --------------------------------------------------------------------
data = []
for n, x in enumerate(EXAMS, 1):
    a, b, code = excerpt(x["file"], x["start"], x["end"], x["plus"])
    data.append({"id": f"e{n:02d}-{x['title'][:30]}", "sec": x["sec"], "title": x["title"],
                 "intro": x["intro"], "file": x["file"], "from": a, "to": b, "code": code,
                 "parts": [{"q": q, "a": ans} for q, ans in x["parts"]]})
template = (HERE / "exam_template.html").read_text(encoding="utf-8")
html = template.replace("/*__DATA__*/[]", json.dumps(data, ensure_ascii=False).replace("</", "<\\/"))
(HERE / "mock_exams.html").write_text(html, encoding="utf-8")
print(f"{len(data):3d}  exams, {sum(len(d['parts']) for d in data)} parts -> quiz/mock_exams.html")


# Pages on our own functions only (R/functions_*.R) -----------------------------
# Quiz: questions of questions.py whose excerpt is in R/, plus the extra ones of
# functions_extra.py. Exams: only those of functions_extra.py (same level as the
# professor's mock exam). One section per file of R/.
from functions_extra import QS_EXTRA, EXAMS_EXTRA  # noqa: E402

FILES = ["functions_data.R", "functions_seasonal.R", "functions_models.R",
         "functions_forecast.R", "functions_evaluation.R"]


def in_R(x):
    return (x["file"] or "").startswith("R/functions_")


def by_file(items):
    return sorted(items, key=lambda x: FILES.index(x["file"].split("/")[1]))


def page(template, old_key, new_key, old_title, new_title):
    html = (HERE / template).read_text(encoding="utf-8")
    html = html.replace(old_key, new_key)
    for t in old_title:
        html = html.replace(t, new_title)
    return html


data = []
for n, q in enumerate(by_file([q for q in QS if in_R(q)] + QS_EXTRA), 1):
    a, b, code = excerpt(q["file"], q["start"], q["end"], q["plus"])
    data.append({"id": f"f{n:03d}-{q['title'][:30]}", "sec": q["file"].split("/")[1],
                 "title": q["title"], "file": q["file"], "from": a, "to": b, "code": code,
                 "q": q["q"], "a": q["a"]})
html = page("template.html", "code-quiz-cpi-bottom-up-v1", "functions-quiz-cpi-v1",
            ["Code quiz: Swiss CPI bottom-up forecast", "Code quiz: CPI bottom-up forecast"],
            "Code quiz: our functions (R/)")
html = html.replace("Questions on our whole code", "Questions on our own functions in R/")
html = html.replace("/*__DATA__*/[]", json.dumps(data, ensure_ascii=False).replace("</", "<\\/"))
(HERE / "functions_quiz.html").write_text(html, encoding="utf-8")
print(f"{len(data):3d}  questions on R/ -> quiz/functions_quiz.html")

data = []
for n, x in enumerate(by_file(EXAMS_EXTRA), 1):
    a, b, code = excerpt(x["file"], x["start"], x["end"], x["plus"])
    data.append({"id": f"fe{n:02d}-{x['title'][:30]}", "sec": x["file"].split("/")[1],
                 "title": x["title"], "intro": x["intro"], "file": x["file"], "from": a,
                 "to": b, "code": code,
                 "parts": [{"q": q, "a": ans} for q, ans in x["parts"]]})
html = page("exam_template.html", "mock-exams-cpi-bottom-up-v1", "functions-exams-cpi-v1",
            ["Mock exams: Swiss CPI bottom-up forecast", "Mock exams: CPI bottom-up forecast"],
            "Mock exams: our functions (R/)")
html = html.replace("/*__DATA__*/[]", json.dumps(data, ensure_ascii=False).replace("</", "<\\/"))
(HERE / "functions_mock_exams.html").write_text(html, encoding="utf-8")
print(f"{len(data):3d}  exams on R/, {sum(len(d['parts']) for d in data)} parts -> quiz/functions_mock_exams.html")
