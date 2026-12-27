"""The cell runner of the course pages (assets/learn/courses/py/cell.py): output, the value of a last expression, and the line that an
error message names. Run: PYTHONPATH=assets/learn/courses/py python _tests/courses/test_cell.py"""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "assets/learn/courses/py"))
import cell

ns = {}


def run(code):
    return json.loads(cell.run(code, ns))


assert run("a = 2\nprint(a)\na + 1") == {"text": "2\n3\n", "charts": [], "error": None}
assert run("def half(x):\n    y = 1/x\n    return y/2")["error"] is None
assert run("b = 3\nb = b - 3\nprint(half(b))")["error"] == "line 3: print(half(b))\nZeroDivisionError: " + run("1/0")["error"].split(": ", 2)[-1]   # the line that calls, not a line of the cell before
assert run("x = 1\ny = 1/0")["error"].startswith("line 2: y = 1/0\nZeroDivisionError")
assert run("x = (1\ny = 2")["error"].startswith("line 1: x = (1\nSyntaxError")
assert run("half(0)")["error"].startswith("line 1: half(0)\nZeroDivisionError")
assert run("def g(x):\n    return 1/x\n\ng(0)")["error"].startswith("line 2: return 1/x")          # inside one cell: the line that fails
assert run("raise ValueError")["error"] == "line 1: raise ValueError\nValueError"
print("cell.py: 8 tests passed")
