"""Helper of the number checks of the course pages: _tests/courses/check_c1-<page>.py (c2- for the second course) recomputes every number of a page from the
statement of the problem, never from the page, and then looks for the result on the page.

    from page_numbers import Page, near
    P = Page("energy-optimization/12-kkt")
    P.answers("p-240", [166.67, 26.67])        the numbers to check of a problem, in order: each within the page's tolerance
    P.says("price of 32")                      a phrase of the page (spaces and line breaks do not matter)
    P.says(f"$P_1 = {p1:.1f}$", f"{cost:,.0f}")      better: phrases built from what you computed (says takes several)
    near(a, b, tol)                            two of your own numbers agree
    P.done()                                   last line: how much was checked

Run: uv run --no-project --python 3.14 --with numpy --with scipy --with cvxpy python _tests/courses/check_c1-12-kkt.py
with PYTHONPATH=assets/learn/courses/py (the course's check script does both). course_tools and meridia can be imported."""
import os
import re
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "..", "..")
sys.path.insert(0, os.path.join(SITE, "assets", "learn", "courses", "py"))


def near(a, b, tol=1e-6):
    if not abs(float(a) - float(b)) <= tol:
        raise AssertionError("%r is not %r (tolerance %g)" % (a, b, tol))
    near.count += 1


near.count = 0


def flat(s):
    return re.sub(r"\s+", " ", s.replace("{,}", ",").replace(r"\$", "$")).strip()


class Page:
    def __init__(self, page):
        self.name = page
        path = page if page.endswith(".qmd") else os.path.join(SITE, "learn", "courses", page + ".qmd")
        with open(path, encoding="utf8") as f:
            self.raw = f.read()
        self.text = flat(self.raw)
        self.count = 0

    def says(self, *phrases):
        for p in phrases:
            if flat(p) not in self.text:
                raise AssertionError("%s does not say: %s" % (self.name, p))
            self.count += 1

    def answers(self, problem, values):
        """the data-answer values of the problem with this id, in order"""
        m = re.search(r"\{#%s\}(.*?)(?=\n#{2,3} |\Z)" % re.escape(problem), self.raw, re.S)
        if not m:
            raise AssertionError("%s has no problem #%s" % (self.name, problem))
        got = [(float(a), t) for a, t in re.findall(r'data-answer="([^"]+)"(?:\s+data-tol="([^"]+)")?', m.group(1))]
        if len(got) != len(values):
            raise AssertionError("#%s has %d numbers to check, not %d" % (problem, len(got), len(values)))
        for (a, t), v in zip(got, values):
            tol = float(t) if t else max(1e-9, abs(a) * 0.005)
            if abs(a - v) > tol / 2:       # the page's answer must sit well inside its own tolerance
                raise AssertionError("#%s: the page has %r, computed %r (tolerance %g)" % (problem, a, v, tol))
            self.count += 1

    def done(self):
        print("%s: %d numbers found on the page, %d more compared" % (self.name, self.count, near.count))
