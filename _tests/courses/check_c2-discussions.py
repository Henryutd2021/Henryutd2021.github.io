"""Paper discussions of the second course: every paper on offer stands in the readings of a session that comes before its meeting and not on
the project page, in the words of the readings; the table of meetings agrees with the entries, the pages to read are as many as the page says,
and the rubric adds up."""
import glob
import os
import re

from page_numbers import SITE, Page, near

P = Page("large-scale-optimization/discussions")
C = os.path.join(SITE, "learn", "courses", "large-scale-optimization")
read = lambda name: open(os.path.join(C, name + ".qmd"), encoding="utf8").read()

# the readings of every session: number -> list of entries
readings = {}
for f in sorted(glob.glob(os.path.join(C, "[0-9][0-9]-*.qmd"))):
    n = int(os.path.basename(f)[:2])
    readings[n] = [e for e in re.findall(r"^- (.*)$", read(os.path.basename(f)[:-4]), re.M) if re.search(r'\]\(https?://', e)]
project = read("project")

# six meetings of four papers, and the table that lists them
meetings = re.findall(r"^## Meeting (\d): (.*?) \{#m\1\}\n\n(.*?)\n\n(.*?)(?=^## )", P.raw, re.M | re.S)
rows = re.findall(r"^\| \[(\d)\. (.*?)\]\(#m\1\) \| (\d+) \| (.*?) \| (.*?) \|$", P.raw, re.M)
near(len(meetings), 6)
near(len(rows), 6)
numbers = lambda s: {n for a, b in re.findall(r"(\d+)(?: to (\d+))?", s) for n in range(int(a), int(b or a) + 1)}
counts = []
for (k, title, intro, body), (k2, title2, week, sess, papers) in zip(meetings, rows):
    assert (k, title) == (k2, title2), title
    week = int(week)
    m = re.match(r"Week (\d+)(?:, after session (\d+))?\. The papers build on sessions (.*)\.$", intro)
    assert m, intro
    near(int(m.group(1)), week)
    assert numbers(m.group(3)) == numbers(sess), title
    last = max(numbers(sess))
    if m.group(2):                                              # the meeting takes place in the week of its last session
        near(int(m.group(2)), last)
        near((last + 1) // 2, week)
    else:
        assert (last + 1) // 2 < week, title
    entries = re.findall(r"^### (.*?) \{#([\w-]+)\}\n\n(.*?)\n\n::: cx-terms\nRead\n:   (.*?)\n\nEverybody looks at\n:   (.*?)\n:::", body, re.M | re.S)
    near(len(entries), 4)
    listed = re.findall(r"\[([^\]]*), (\d{4})\]\(#([\w-]+)\)", papers)
    assert [x[2] for x in listed] == [e[1] for e in entries], title
    for (names, year, _), (_, key, ref, what, look) in zip(listed, entries):
        link = re.search(r"\]\((https?://\S+?)\) ", ref).group(1)
        home = [n for n, es in readings.items() for e in es if link.lower() in e.lower()]
        assert home and min(home) in numbers(sess), (key, home)
        assert link.lower() not in project.lower(), key
        assert names.split(" and ")[0] in ref, names
        assert re.search(r"\b%s\b" % year, ref), key
        quote = re.search(r"\[(.*?)\]\(", ref).group(1)          # the title in the words of the readings
        assert any(quote in e for n in home for e in readings[n]), quote
        lists = re.findall(r"pages (\d+(?:–\d+)?(?:(?:, | and )\d+(?:–\d+)?)*)", what)
        pages = sum(int(b or a) - int(a) + 1 for x in lists for a, b in re.findall(r"(\d+)(?:–(\d+))?", x)) or int(re.search(r"(\d+) pages\.", what).group(1))
        counts.append(pages)
        assert 8 <= pages <= 20, (key, pages, what)
        assert look.endswith("?"), key
        near.count += 6
near(len(counts), 24)
near(min(counts), 8)
near(max(counts), 20)
P.says("All 24 can be read free of charge", "8 to 20 pages", "20 points in all")

# the rubric, the hour and the time
rubric = re.search(r"\{#brief\}(.*?)\n## ", P.raw, re.S).group(1)
near(sum(int(x) for x in re.findall(r"\| (\d+) \|$", rubric, re.M)), 20)
P.says("15 to 60")
near(4 * (10 + 5), 60)
P.says("On the 12 instances that both versions solve", "There are 20 instances. Eight were solved by neither")
near(12 + 8, 20)
P.says("About four hours, once during the term: two for your paper, one for the brief and the other three papers, one for the meeting")
near(2 + 1 + 1, 4)
P.done()
