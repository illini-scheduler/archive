"""python -m unittest: how the files are made, and that nothing that must stay out is in the folders."""

import csv
import json
import unittest

import archive as a


def row(prof="Zhang, Li", **grades):
    return {"Subject": "FIN", "Number": "221", "Course Title": "Corporate Finance", "Primary Instructor": prof,
            **{g: str(grades.get(g.replace("+", "p").replace("-", "m"), 0)) for g in [*a.POINTS, "W"]}}


class Making(unittest.TestCase):
    def test_gpa_by_class_and_professor(self):
        rows = [row(A=20, B=10, W=2), row("Lee, K", A=0, C=30)]
        [c] = a.gpas(rows, ["Subject", "Number"])
        self.assertEqual((c["gpa"], c["students"], c["pct_a"], c["pct_c"]), ("2.83", 62, 33.3, 50.0))
        self.assertEqual([p["gpa"] for p in a.gpas(rows, ["Subject", "Number", "Primary Instructor"])], ["2.00", "3.67"])

    def test_a_withheld_class_stops_the_run(self):
        with self.assertRaises(SystemExit):
            a.gpas([row(A=20)], ["Subject", "Number"])

    def test_only_named_fields_leave_a_course_file(self):
        meeting = {"d": 2 + 8, "s": 570, "e": 650, "b": "Wohlers Hall", "r": "141"}
        course = {"subject": "FIN", "number": "221", "title": "Corporate Finance", "credits": "3 hours.",
                  "description": "", "prereq": "", "geneds": {"categories": []}, "instructors": {"x": {"rmp": {"quality": 4.5}}},
                  "terms": {"2026-fa": {"sections": [{"crn": "1", "code": "AL1", "type_name": "Lecture", "title": "",
                                                      "credits": "", "instructors_raw": ["Gao, M"], "text": "", "meetings": [meeting]}]}}}
        courses, [s] = a.from_site({"course/FIN/221.json": json.dumps(course).encode()}, "2026-fa")
        self.assertEqual((s["days"], s["start"], s["end"], s["professors"]), ("TR", "09:30", "10:50", "Gao, M"))
        self.assertNotIn("4.5", json.dumps([courses, s]))

    def test_times_terms_and_mixed_encodings(self):
        self.assertEqual([a.to_24h(x) for x in ("09:30 AM", "12:00 PM", "12:15 AM", "01:05 PM", "ARRANGED")],
                         ["09:30", "12:00", "00:15", "13:05", ""])
        self.assertEqual([a.wanted(t) for t in ("2026-sp", "2026-su", "2026-fa", "2027-wi", "x")], [False, True, True, True, False])
        self.assertEqual(a.text("é\n".encode() + "é\n".encode("cp1252")), "é\né\n")


class Folders(unittest.TestCase):
    def test_every_file_has_only_its_columns(self):
        allowed = {"courses.csv": a.COURSES, "sections.csv": a.SECTIONS, "gpa-by-class.csv": a.BY_CLASS,
                   "gpa-by-professor.csv": a.BY_PROFESSOR, "terms.csv": a.TERMS}
        files = list(a.HERE.glob("**/*.csv"))
        self.assertTrue(files)
        for f in files:
            with open(f, newline="", encoding="utf-8-sig") as fh:
                self.assertEqual(next(csv.reader(fh)), allowed[f.name], f)

    def test_no_small_class_and_counts_match(self):
        for t in a.read(a.HERE / "terms.csv"):
            folder = a.HERE / t["term"]
            for name in ("gpa-by-class.csv", "gpa-by-professor.csv"):
                for r in a.read(folder / name):
                    self.assertGreaterEqual(int(r["students"]), a.MIN_STUDENTS, r)
                    self.assertTrue(0 <= float(r["gpa"]) <= 4, r)
            self.assertEqual(int(t["sections"]), len({s["crn"] for s in a.read(folder / "sections.csv")}))
            listed = {(c["subject"], c["number"]) for c in a.read(folder / "courses.csv")}
            self.assertTrue({(s["subject"], s["number"]) for s in a.read(folder / "sections.csv")} <= listed)


if __name__ == "__main__":
    unittest.main()
