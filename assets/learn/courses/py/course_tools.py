"""course_tools: the small helper module of the energy optimization courses.

In the browser the course pages load it for you. On your own computer, keep this file next to your script or notebook.

    from course_tools import chart, load, about

    chart(x, y)                                    one line
    chart(x, {"Load": a, "Wind": b}, kind="step")  several series; kind: line, step, area, bar, stack, dots
    d = load("island_2025")                        a dict of NumPy arrays (one per column)
    about("island_2025")                           where the numbers come from

© 2026 Honglin Li. All rights reserved. Free to run and change for your own study;
terms: https://henryutd2021.github.io/copyright.html
"""
import json
import os
import sys

BROWSER = sys.platform == "emscripten"
SITE = "https://henryutd2021.github.io/assets/learn/courses/data/"   # used on your own computer when data/ is missing
KINDS = ("line", "step", "area", "bar", "stack", "dots")
_charts = []        # what the page draws after a cell has run
_base = SITE        # the page sets its own address here


def _num(v):
    """A plain number for JSON, short; None for a gap."""
    if v is None:
        return None
    v = float(v)
    if v != v or v in (float("inf"), float("-inf")):
        return None
    v = float("%.6g" % v)
    return int(v) if v == int(v) and abs(v) < 1e15 else v


def chart(x, series, kind="line", xlabel="", ylabel="", title="", marks=None, refs=None, ymin=None, ymax=None):
    """Draw a chart. x: numbers, or names for bars. series: a list of numbers, or {name: list}.
    marks: [(x, y, "label")] points to name. refs: [(y, "label")] horizontal lines."""
    if kind not in KINDS:
        raise ValueError("kind must be one of " + ", ".join(KINDS))
    if not hasattr(series, "items"):
        series = {ylabel or "value": series}
    x = list(x)
    names = any(isinstance(v, str) for v in x)
    if names and kind not in ("bar", "stack"):
        raise ValueError("names on the x axis need kind='bar' or kind='stack'")
    data = {str(k): [_num(v) for v in ys] for k, ys in series.items()}
    for k, ys in data.items():
        if len(ys) != len(x):
            raise ValueError("series %r has %d values, x has %d" % (k, len(ys), len(x)))
    spec = {"kind": kind, "x": [str(v) for v in x] if names else [_num(v) for v in x], "series": data}
    for key, val in (("xlabel", xlabel), ("ylabel", ylabel), ("title", title)):
        if val:
            spec[key] = val
    if marks:
        spec["marks"] = [[_num(a), _num(b), str(c)] for a, b, c in marks]
    if refs:
        spec["refs"] = [[_num(a), str(b)] for a, b in refs]
    if ymin is not None:
        spec["ymin"] = _num(ymin)
    if ymax is not None:
        spec["ymax"] = _num(ymax)
    _charts.append(spec)
    if not BROWSER and not os.environ.get("COURSE_NO_PLOT"):
        _matplotlib(spec)


def _matplotlib(s):
    """The same chart with matplotlib, on your own computer."""
    try:
        import matplotlib.pyplot as plt
    except ImportError:
        print("[chart: %s; install matplotlib to see it]" % (s.get("title") or ", ".join(s["series"])))
        return
    names = any(isinstance(v, str) for v in s["x"])
    x = list(range(len(s["x"]))) if names else s["x"]
    n, base = len(s["series"]), [0.0] * len(x)
    step = min((b - a for a, b in zip(x, x[1:])), default=1) or 1
    fig, ax = plt.subplots(figsize=(7, 3.4))
    for i, (name, ys) in enumerate(s["series"].items()):
        ys = [float("nan") if v is None else v for v in ys]
        if s["kind"] == "bar":
            w = 0.8 * step / n
            ax.bar([v + (i - (n - 1) / 2) * w for v in x], ys, w, label=name)
        elif s["kind"] == "stack":
            ax.bar(x, ys, step if not names else 0.8, bottom=base, label=name, align="center" if names else "edge")
            base = [a + b for a, b in zip(base, ys)]
        elif s["kind"] == "step":
            ax.step(x, ys, where="post", label=name)
        elif s["kind"] == "dots":
            ax.plot(x, ys, "o", label=name)
        else:
            ax.plot(x, ys, label=name)
            if s["kind"] == "area":
                ax.fill_between(x, ys, alpha=0.2)
    if names:
        ax.set_xticks(x, s["x"])
    for a, b, c in s.get("marks", []):
        ax.plot([a], [b], "ko"); ax.annotate(c, (a, b), textcoords="offset points", xytext=(6, 6))
    for y, c in s.get("refs", []):
        ax.axhline(y, linestyle="--", color="gray"); ax.annotate(c, (x[-1], y), ha="right", va="bottom")
    ax.set(xlabel=s.get("xlabel", ""), ylabel=s.get("ylabel", ""), title=s.get("title", ""))
    if s.get("ymin") is not None or s.get("ymax") is not None:
        ax.set_ylim(s.get("ymin"), s.get("ymax"))
    if n > 1:
        ax.legend()
    fig.tight_layout(); plt.show()


_cache = {}


def _table(name):
    if name in _cache:
        return _cache[name]
    here = os.path.dirname(os.path.abspath(__file__))       # data/ beside this file, or beside its folder
    near = [f for f in (os.path.join(here, d, name + ".json") for d in ("data", "../data")) if os.path.exists(f)]
    if near:
        with open(near[0], encoding="utf8") as f:
            text = f.read()
    elif BROWSER:
        from pyodide.http import open_url
        text = open_url(_base + name + ".json").read()
    else:
        from urllib.request import urlopen
        with urlopen(SITE + name + ".json") as r:
            text = r.read().decode("utf8")
    try:
        _cache[name] = json.loads(text)
    except ValueError:
        raise ValueError("no course data called %r" % name) from None
    return _cache[name]


def load(name):
    """A course data set as {column: NumPy array} (plain lists of words stay lists)."""
    import numpy as np
    out = {}
    for k, v in _table(name)["columns"].items():
        out[k] = v if any(isinstance(a, str) for a in v) else np.array(v, dtype=float)
    return out


def about(name):
    """Where a data set comes from and what its columns mean."""
    print(_table(name)["about"])
