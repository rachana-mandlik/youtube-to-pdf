import json
import re
import subprocess
from collections import Counter
from html import escape
from pathlib import Path
from threading import Lock

MODEL = Path(__file__).resolve().parents[1] / ".tmp/notes"
busy = Lock()


def sections(captions):
    parts = []
    size = 0
    for line in captions:
        text = " ".join(line.text.split())
        if not text:
            continue
        if not parts or size + len(text) > 5400 or (size > 3400 and parts[-1][1][-1].endswith((".", "!", "?"))):
            parts.append((int(line.start), []))
            size = 0
        parts[-1][1].append(text)
        size += len(text) + 1
    return [(t, " ".join(lines)) for t, lines in parts]


def excerpt(text):
    sentences = re.split(r"(?<=[.!?])\s+", text)
    choices = [s for s in sentences if 6 <= len(s.split()) <= 45]
    if not choices:
        words = text.split()
        choices = [" ".join(words[i:i+35]) for i in range(0, len(words), 35)]
    def terms(s):
        return set(re.findall(r"[a-z]{5,}", s.lower())) - set("there these their which would could about because where really going right think".split())
    counts = Counter(w for s in choices for w in terms(s))
    def score(s):
        return sum(counts[w] for w in terms(s)) / max(1, len(s.split()))**0.6
    best = sorted(dict.fromkeys(choices), key=score, reverse=True)[:2]
    return {"heading": "Key excerpts", "points": sorted(best, key=choices.index)}


def decode(line, text):
    try:
        raw = json.loads(line)
        obj = json.loads(raw[raw.index("{"):raw.rindex("}")+1])
        if (isinstance(obj["heading"], str) and 0 < len(obj["heading"]) <= 100
                and isinstance(obj["points"], list) and 1 <= len(obj["points"]) <= 4
                and all(isinstance(s, str) and 0 < len(s) <= 450 for s in obj["points"])):
            return obj
    except (ValueError, KeyError, TypeError, AttributeError):
        pass
    return excerpt(text)


def chart(text):
    # Compare only explicit percentage changes in a single sentence.
    match = re.search(r'\bfrom (\d{1,3}(?:\.\d+)?)\s*(?:%|percent) to (\d{1,3}(?:\.\d+)?)\s*(?:%|percent)(?!age)', text, re.I)
    if not match or max(map(float, match.groups())) > 100:
        return ""
    context = re.split(r'(?<=[.!?])\s+', text[:match.start()])[-1]
    if not context.strip() or len(context) > 130:
        return ""
    bars = "".join(f'<div class="bar">{name}<aside><div style="width:{v}%"></div></aside><strong>{v}%</strong></div>'
                   for name, v in zip(("From", "To"), match.groups()))
    return f'<figure>{escape(context + match.group())}…{bars}</figure>'


def diagram(obj):
    labels = obj.get("labels")
    kind = obj.get("diagram")
    if (kind not in ("process", "parts") or not isinstance(labels, list)
            or not 2 <= len(labels) <= 4 or not all(isinstance(s, str) and 0 < len(s) <= 65 for s in labels)):
        return ""
    if kind == "process" and "points" in obj:
        # Avoid implying causality or order when the model merely lists terms.
        prose = " ".join(obj["points"]).lower()
        sequence = re.search(r"\b(first|then|next|finally|before|after|followed by|steps?)\b", prose)
        layered = labels[0].lower() == "input layer" and labels[-1].lower() == "output layer"
        cursor = 0
        for label in labels:
            pos = prose.find(label.lower(), cursor)
            if pos < 0:
                sequence = False
                break
            cursor = pos + len(label)
        if not (layered or sequence):
            kind = "parts"
    nodes = [f'<span>{escape(s)}</span>' for s in labels]
    join = '<strong>→</strong>' if kind == 'process' else ''
    return f'<div class="{kind}">{join.join(nodes)}</div>'


def summary(title, key, captions):
    chunks = sections(captions)
    lines = []
    if MODEL.is_file() and len(chunks) <= 24:
        try:
            with busy:
                result = subprocess.run([MODEL], input=json.dumps([s for _, s in chunks]),
                                        text=True, capture_output=True, timeout=120, check=True)
            lines = result.stdout.splitlines()
        except (OSError, subprocess.SubprocessError):
            pass
    content = ""
    if len(chunks) > 24:
        chunks = [chunks[round(i*(len(chunks)-1)/23)] for i in range(24)]
    for i, (start, text) in enumerate(chunks):
        obj = decode(lines[i], text) if len(lines) == len(chunks) else excerpt(text)
        points = "".join(f"<li>{escape(s)}</li>" for s in obj["points"])
        content += f"""<section><a href="https://youtu.be/{key}?t={start}">{start//60:02}:{start%60:02}</a>
        <h2>{escape(obj['heading'])}</h2><ul>{points}</ul>{chart(text) or diagram(obj)}</section>"""
    return """<!doctype html><meta charset=utf-8><style>
    body{font:11pt/1.37 Arial;color:#19283b;overflow-wrap:anywhere;-webkit-print-color-adjust:exact}
    header{font:bold 10pt Arial;letter-spacing:2px;color:#0b706a}
    h1{font: bold 23pt/1.15 Arial;margin:10px 0}
    p{color:#536579;font-size:10pt;margin:5px 0 22px}
    section{break-inside:avoid;border-top:1px solid #ccd7e4;padding:12px 0 14px}
    h2{font-size:15pt;margin:0 62px 8px 0}
    a,strong,li::marker{font-weight:bold;color:#0b706a}
    a{float:right}ul{padding-left:20px;margin:6px 0}li{margin:5px 0}
    .process,.parts,.bar{display:flex;align-items:center;gap:8px;margin-top:14px}
    span{flex:1;background:#e3f4f1;text-align:center;padding:10px 5px;border-radius:6px;font:bold 10pt/1.4 Arial}
    .parts{border-top:2px solid #858ac1;align-items:stretch}
    .parts span{background:#eeeffb;border-top:4px solid #858ac1;border-radius:0 0 6px 6px}
    figure{background:#f2f6fa;padding:14px;margin:12px 0 0;font-size:10pt}
    aside{flex:1;background:#d7e3ed}aside div{background:#0b827b;height:12px}
    .bar strong{width:60px}.bar{display:grid;grid-template-columns:42px 1fr 60px}
    </style>""" + f"""<title>{escape(title)} — Summary</title><header>STUDY NOTES</header>
    <h1 dir="auto">{escape(title)}</h1><p>Automatically prepared from English captions. Select a timestamp to check the source.</p>{content}"""
