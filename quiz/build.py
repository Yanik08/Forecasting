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
