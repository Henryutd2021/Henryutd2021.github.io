"""How a course page runs a Python cell: like a notebook, printed text and then the value of a last expression.
Used in two places so that they cannot differ: the page's worker (components/pyworker.js) and the build check that writes
the expected output under every cell."""
import ast
import contextlib
import io
import json
import linecache
import sys
import traceback


def _error(e, code, name):
    """The message a student needs: the line of this cell, then what went wrong. When a function of an earlier cell fails,
    the line is the one here that called it."""
    if isinstance(e, SyntaxError):
        line = e.lineno
    else:
        frames = [f for f in traceback.extract_tb(e.__traceback__) if f.filename == name]
        line = frames[-1].lineno if frames else None
    head = ""
    if line and line <= len(code.splitlines()):
        head = "line %d: %s\n" % (line, code.splitlines()[line - 1].strip())
    text = str(e.msg if isinstance(e, SyntaxError) else e).strip().splitlines()
    return head + type(e).__name__ + (": " + "\n".join(text[:8]) if text else "")


def run(code, ns):
    """Run one cell in the namespace ns; returns JSON {text, charts, error}."""
    import course_tools
    course_tools._charts.clear()
    buf, err = io.StringIO(), None
    ns["__cell__"] = ns.get("__cell__", 0) + 1; name = "cell %d" % ns["__cell__"]   # every run has its own name in a traceback
    linecache.cache[name] = (len(code), None, code.splitlines(True), name)
    with contextlib.redirect_stdout(buf):
        try:
            tree, last = ast.parse(code, name), None
            if tree.body and isinstance(tree.body[-1], ast.Expr):
                last = ast.Expression(tree.body.pop().value)
            exec(compile(tree, name, "exec"), ns)
            if last is not None:
                v = eval(compile(last, name, "eval"), ns)
                if v is not None:
                    print(repr(v))
        except KeyboardInterrupt:
            raise
        except BaseException as e:
            err = _error(e, code, name)
        sys.stdout.flush()
    return json.dumps({"text": buf.getvalue(), "charts": list(course_tools._charts), "error": err})
