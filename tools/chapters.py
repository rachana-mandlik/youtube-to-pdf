"""Read chapter names from the watch response already fetched for captions."""
from bisect import bisect_right
import json
import re


class VideoCaptions(list):
    def __init__(self, passages, chapters):
        super().__init__(passages)
        self.chapters = chapters


def chapter_marks(html):
    # Prefer the timestamps supplied in the description over automatic chapters.
    desc = re.search(r'"shortDescription"\s*:\s*("(?:[^"\\]|\\.)*")', html)
    if desc:
        try:
            description = json.loads(desc[1])
        except ValueError:
            description = ""
        marks = []
        for line in description.splitlines():
            match = re.match(r'^\s*[-•*\[( ]*(?:(\d{1,2}):)?(\d{1,3}):([0-5]\d)\b[\])\s:–—|-]+(.{1,160})$', line)
            if not match:
                continue
            h,m,s,name = match.groups()
            t = int(h or 0)*3600 + int(m)*60 + int(s)
            if not marks and t != 0:
                continue
            if (not marks or t > marks[-1][0]) and name.strip():
                marks.append((t, name.strip()))
        if len(marks) >= 2:
            return marks
    marks = {}
    for match in re.finditer(r'"chapterRenderer"\s*:\s*\{\s*"title"\s*:\s*\{\s*"simpleText"\s*:\s*("(?:[^"\\]|\\.)*")\s*\}\s*,\s*"timeRangeStartMillis"\s*:\s*(\d+)',html):
        try:
            name=json.loads(match[1]).strip()
        except ValueError:
            continue
        if name:
            marks[int(match[2])//1000]=name[:160]
    return sorted(marks.items()) if 0 in marks and len(marks)>=2 else []


def partition(captions):
    """Keep caption lines in order and never split one chapter across another."""
    marks = getattr(captions, "chapters", [])
    starts = [t for t, _ in marks]
    groups = []
    previous = None
    for line in captions:
        if not line.text.strip():
            continue
        i = bisect_right(starts, line.start) - 1
        if i != previous:
            groups.append((marks[i] if i >= 0 else (int(line.start), ""), []))
            previous = i
        groups[-1][1].append(line)
    return groups
