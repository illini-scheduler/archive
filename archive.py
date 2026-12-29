"""Saves every term since Summer 2026 as CSV files: classes, who taught them, and GPAs. README.md says what's in each.

    python archive.py          update the folders here (standard library only, Python 3.11+)

Classes come from illini-scheduler/data's public `site-data` branch, which its nightly run reads from Course Explorer,
and from Wade Fagen-Ulmschneider's copy for a term that branch no longer has. GPAs come from Wade's GPA dataset. Only
the columns named below are ever written, so ratings and anything students wrote can't get in.
"""

import csv
import html
import io
import json
import math
import re
import tarfile
import urllib.request
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).parent
FIRST_TERM = (2026, "su")
SEASONS = ["wi", "sp", "su", "fa"]  # in calendar order
WADE = "https://raw.githubusercontent.com/wadefagen/datasets/main/"
REPO = "https://codeload.github.com/illini-scheduler/data/tar.gz/refs/heads/"

COURSES = ["subject", "number", "title", "credits", "description", "prerequisites", "gen_eds"]
SECTIONS = ["subject", "number", "title", "crn", "section", "type", "topic", "credits", "days", "start", "end",
            "building", "room", "professors", "notes"]
GPA = ["gpa", "students", "pct_a", "pct_b", "pct_c", "pct_d_or_f", "pct_w"]
BY_CLASS = ["subject", "number", "title", *GPA]
BY_PROFESSOR = ["subject", "number", "title", "professor", *GPA]
TERMS = ["term", "courses", "sections", "classes_with_gpa", "classes_read", "classes_from"]

# The site's own scale (illini-scheduler/data pipeline/gpa.py)
POINTS = {"A+": 4.0, "A": 4.0, "A-": 3.67, "B+": 3.33, "B": 3.0, "B-": 2.67, "C+": 2.33, "C": 2.0, "C-": 1.67,
          "D+": 1.33, "D": 1.0, "D-": 0.67, "F": 0.0}
MIN_STUDENTS = 21  # the University withholds sections of 20 or fewer students (FERPA)


def wanted(term: str) -> bool:
    m = re.fullmatch(r"(\d{4})-(wi|sp|su|fa)", term)
    return bool(m) and (int(m[1]), SEASONS.index(m[2])) >= (FIRST_TERM[0], SEASONS.index(FIRST_TERM[1]))


def get(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "illini-scheduler-archive"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()


def branch(name: str) -> dict[str, bytes]:
    """Every file on a branch of illini-scheduler/data, by its path. Read in memory: nothing is unpacked to disk."""
    with tarfile.open(fileobj=io.BytesIO(get(REPO + name)), mode="r:gz") as tar:
        return {m.name.split("/", 1)[1]: tar.extractfile(m).read() for m in tar if m.isfile()}


def text(body: bytes) -> str:
    """Wade's files mix UTF-8 and Windows-1252 from line to line."""
    def line(x: bytes) -> str:
        try:
            return x.decode("utf-8")
        except UnicodeDecodeError:
            return x.decode("cp1252", errors="replace")
    return "".join(line(x) for x in body.splitlines(keepends=True)).removeprefix("\ufeff")


def write(path: Path, columns: list[str], rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8-sig") as f:  # the mark lets Excel show accents
        w = csv.DictWriter(f, columns, lineterminator="\n")  # an unknown column is an error
        w.writeheader()
        w.writerows(rows)


def read(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def clock(minutes: int | None) -> str:
    return "" if minutes is None else f"{minutes // 60:02}:{minutes % 60:02}"


def from_site(files: dict[str, bytes], term: str) -> tuple[list[dict], list[dict]]:
    courses, sections = [], []
    for name in sorted(n for n in files if re.fullmatch(r"course/[^/]+/[^/]+\.json", n)):
        c = json.loads(files[name])
        if not (c["terms"].get(term) or {}).get("sections"):
            continue
        who = {"subject": c["subject"], "number": c["number"], "title": c["title"]}
        courses.append({**who, "credits": c["credits"], "description": c["description"], "prerequisites": c["prereq"],
                        "gen_eds": "; ".join(c["geneds"]["categories"])})
        for s in c["terms"][term]["sections"]:
            for m in s["meetings"] or [{"d": 0, "s": None, "e": None, "b": "", "r": ""}]:
                sections.append({**who, "crn": s["crn"], "section": s["code"], "type": s["type_name"],
                                 "topic": s["title"], "credits": s["credits"],
                                 "days": "".join(d for i, d in enumerate("MTWRFSU") if m["d"] >> i & 1),
                                 "start": clock(m["s"]), "end": clock(m["e"]), "building": m["b"], "room": m["r"],
                                 "professors": "; ".join(s["instructors_raw"]), "notes": s["text"]})
    return courses, sections


def to_24h(t: str) -> str:
    m = re.fullmatch(r"(\d{1,2}):(\d{2}) ?([AP])M", t.strip())
    return f"{int(m[1]) % 12 + 12 * (m[3] == 'P'):02}:{m[2]}" if m else ""


def from_wade(body: str) -> tuple[list[dict], list[dict]]:
    courses, sections = {}, []
    for r in csv.DictReader(io.StringIO(body)):
        r = {k: html.unescape(v or "").strip() for k, v in r.items()}
        who = {"subject": r["Subject"], "number": r["Number"], "title": r["Name"]}
        prereq = re.search(r"Prerequisites?: (.+)", r["Section Info"] or r["Description"])
        courses.setdefault((r["Subject"], r["Number"]), {
            **who, "credits": r["Credit Hours"], "description": r["Description"],
            "prerequisites": prereq[1] if prereq else "", "gen_eds": r["Degree Attributes"]})
        if r["CRN"]:
            sections.append({**who, "crn": r["CRN"], "section": r["Section"], "type": r["Type"],
                             "topic": r["Section Title"], "credits": r["Section Credit Hours"],
                             "days": r["Days of Week"], "start": to_24h(r["Start Time"]), "end": to_24h(r["End Time"]),
                             "building": r["Building"], "room": r["Room"], "professors": r["Instructors"], "notes": ""})
    return list(courses.values()), sections


def gpas(rows: list[dict], key: list[str]) -> list[dict]:
    """The average GPA of each group of rows, by `key`. Stops if a class the University withholds is in the source.
    fsum, because sum() rounds differently from Python 3.12 on."""
    groups: dict[tuple, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    title = {}
    for r in rows:
        n = {g: int(float(r[g] or 0)) for g in [*POINTS, "W"]}
        graded = sum(n[g] for g in POINTS)
        if graded < MIN_STUDENTS:
            raise SystemExit(f"{r['Subject']} {r['Number']} has {graded} graded students: withheld classes must stay out")
        k = tuple(r[c] for c in key)
        title.setdefault(k, r["Course Title"])
        for g, v in n.items():
            groups[k][g] += v
    out = []
    for k, n in sorted(groups.items()):
        graded = sum(n[g] for g in POINTS)
        pct = {f"pct_{x}": round(100 * sum(n[g] for g in POINTS if g[0] == x.upper()) / graded, 1) for x in "abc"}
        out.append({"subject": k[0], "number": k[1], "title": title[k], **({"professor": k[2]} if len(k) > 2 else {}),
                    "gpa": f"{math.fsum(POINTS[g] * n[g] for g in POINTS) / graded:.2f}", "students": graded + n["W"], **pct,
                    "pct_d_or_f": round(100 * sum(n[g] for g in POINTS if g[0] in "DF") / graded, 1),
                    "pct_w": round(100 * n["W"] / (graded + n["W"]), 1)})
    return out


def save_classes(folder: Path, courses: list[dict], sections: list[dict]) -> None:
    """A read that lost a fifth of the sections is broken, so it stops here instead of replacing a good one."""
    new, old = len({s["crn"] for s in sections}), len({s["crn"] for s in read(folder / "sections.csv")})
    if not new or new < 0.8 * old:
        raise SystemExit(f"{folder.name}: only {new} sections, and {old} are saved")
    write(folder / "courses.csv", COURSES, courses)
    write(folder / "sections.csv", SECTIONS, sections)


def main() -> None:
    known = {t["term"]: t for t in read(HERE / "terms.csv")}
    site = branch("site-data")
    meta = json.loads(site["meta.json"])
    for term, info in meta["terms"].items():
        # a term that came from the backup copy lacks notes and some professors: keep what's saved
        if wanted(term) and (info["source"] == "cis-api" or term not in known):
            save_classes(HERE / term, *from_site(site, term))
            known[term] = {"term": term, "classes_read": info["checked_at"][:10], "classes_from": "Course Explorer"}

    graded = defaultdict(list)
    for r in csv.DictReader(io.StringIO(text(get(WADE + "gpa/uiuc-gpa-dataset.csv")))):
        if wanted(r["YearTerm"]):
            graded[r["YearTerm"]].append(r)
    for term, rows in graded.items():
        if term not in known:  # over before the archive began
            save_classes(HERE / term, *from_wade(text(get(f"{WADE}course-catalog/data/{term}.csv"))))
            known[term] = {"term": term, "classes_read": "", "classes_from": "Wade Fagen-Ulmschneider's copy"}
        write(HERE / term / "gpa-by-class.csv", BY_CLASS, gpas(rows, ["Subject", "Number"]))
        write(HERE / term / "gpa-by-professor.csv", BY_PROFESSOR, gpas(rows, ["Subject", "Number", "Primary Instructor"]))

    for term, t in known.items():
        folder = HERE / term
        t["courses"] = len(read(folder / "courses.csv"))
        t["sections"] = len({s["crn"] for s in read(folder / "sections.csv")})
        t["classes_with_gpa"] = len(read(folder / "gpa-by-class.csv")) or ""
    order = sorted(known, key=lambda t: (t[:4], SEASONS.index(t[5:])))
    write(HERE / "terms.csv", TERMS, [known[t] for t in order])

    # degree requirements and exam credit, by catalog year. Files are added and updated, never deleted: once a new
    # catalog is out, the data repository no longer has the old year's
    for name, body in branch("main").items():
        m = re.fullmatch(r"data/(degrees|ap-credit|ib-credit|test-credit)/([\w.-]+\.yaml)", name)
        if not m:
            continue
        year = re.search(rb"^(?:catalog_year|year): *'?(\d{4}-\d{4})", body, re.M)
        if year and year[1] >= b"2026-2027":
            out = HERE / "catalog" / year[1].decode() / (f"degrees/{m[2]}" if m[1] == "degrees" else f"{m[1]}.yaml")
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(body)


if __name__ == "__main__":
    main()
