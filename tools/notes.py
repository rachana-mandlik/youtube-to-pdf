import json
import re
import subprocess
from collections import Counter
from html import escape
from pathlib import Path
from threading import Lock

MODEL = Path(__file__).resolve().parents[1] / ".tmp/notes-v2"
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


def clean(value):
    return " ".join(value.split()) if isinstance(value, str) else ""


def md(value):
    return re.sub(r'([\\`*_{}\[\]|~#])', r'\\\1', escape(clean(value), quote=False))


def label(value):
    text = re.sub(r'[^\w ():/.,$%+−–-]', ' ', clean(value))
    return " ".join(text.strip(" .").split()[:6]) or "Review"


def link(key, start):
    return f"[{start//60:02}:{start%60:02}](https://youtu.be/{key}?t={start})"


def numbers(text):
    return set(re.findall(r"\d+(?:\.\d+)?", text.replace(",", "")))


def decode(line, text):
    try:
        obj = json.loads(json.loads(line))
        if not isinstance(obj, dict):
            return {}
    except (ValueError, TypeError):
        return {}
    fields = {}
    for field in ("term", "definition", "idea", "step", "review", "answer"):
        value = clean(obj.get(field))
        if value and len(value) < 450 and numbers(value) <= numbers(text):
            fields[field] = value
    steps = obj.get("process")
    if isinstance(steps, list) and 2 <= len(steps) <= 4 and all(
            clean(s) and len(s.split()) <= 7 and numbers(s) <= numbers(text) for s in steps):
        fields["process"] = steps
    return fields


def generate(chunks):
    if not MODEL.is_file():
        return []
    answers = []
    with busy:
        for i in range(0, len(chunks), 6):
            batch = chunks[i:i+6]
            try:
                result = subprocess.run([MODEL], input=json.dumps([s for _, s in batch]),
                                        text=True, capture_output=True, timeout=160, check=True)
                lines = result.stdout.splitlines()
                if len(lines) != len(batch):
                    return answers
                answers.extend(decode(line, s) for line, (_, s) in zip(lines, batch))
            except (OSError, subprocess.SubprocessError):
                break
    return answers


def fence(source):
    return "```mermaid\n" + source + "\n```"


def flow(labels):
    nodes = [f'P{i}["{label(text)}"]' for i, text in enumerate(labels)]
    return fence("flowchart TD\n    " + " --> ".join(nodes))


def mindmap(terms):
    return fence('mindmap\n  root["Core concepts"]\n' + "\n".join(
        f'    C{i}["{label(term)}"]' for i, term in enumerate(terms[:6])))


NUMBER = r'(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?'
MEASURE = re.compile(rf'(?<![\w.\-])(?P<currency>[$€£])?(?P<num>{NUMBER})\s*(?P<unit>%|[a-zA-Z]{{1,22}}\b)?')
SKIP = set("a an and or to in for with from of the as is was are by on it that at which has this be so but well if then out specific different each times between only you we i".split())


def contrast(chunks, key):
    # A categorical comparison needs no invented numerical scale.
    for t, text in chunks:
        match = re.search(r"([^.!?]{4,110})\s+(whereas|versus|vs\.?|while|rather than)\s+([^.!?]{3,110})(?=[.!?]|$)", text, re.I)
        if match:
            a, relation, b = map(clean, match.groups())
            return (f"### Comparison · {link(key, t)}\n\n| Caption A | Relationship | Caption B |\n"
                    f"| --- | --- | --- |\n| {md(a)} | {md(relation)} | {md(b)} |\n\n" +
                    fence(f'flowchart LR\n    A0["{label(a)}"] ---|{label(relation)}| B0["{label(b)}"]'))
    return ""


def comparison(chunks, key):
    groups = {}
    for start, text in chunks:
        change = re.search(rf"\bfrom ({NUMBER}) to ({NUMBER})(?![\d.]*\d)(?:\s*(%|[a-zA-Z]+))?", text, re.I)
        if change:
            unit = (change[3] or "value").lower()
            if unit in SKIP:
                unit = "value"
            for idx, name in [(1, "From"), (2, "To")]:
                groups.setdefault(unit, {}).setdefault(change[idx].replace(",", ""), (name + " — " + change[0], start))
        for match in MEASURE.finditer(text):
            unit = match['currency'] or (match['unit'] or '').lower()
            if unit in SKIP or not unit or (match.start() and text[match.start()-1] in "−–"):
                continue
            if unit == 'percent':
                unit = '%'
            value = match['num'].replace(',', '')
            if len(value) > 12:
                continue
            left = text[:match.start()].split()[-5:]
            right = text[match.end():].split()[:4]
            context = re.sub(r" +([,.;])", r"\1", " ".join(left + [match.group().strip()] + right))
            groups.setdefault(unit, {}).setdefault(value, (context, start))
    if not groups:
        return contrast(chunks, key)
    if all(len(values) == 1 for values in groups.values()):
        qualitative = contrast(chunks, key)
        if qualitative:
            return qualitative
    unit, rows = max(groups.items(), key=lambda item: len(item[1]))
    rows = list(rows.items())[:6]
    table = [f"### Figures in context ({md(unit)})", "", "| ID | Caption excerpt | Value | Source |", "| --- | --- | ---: | --- |"]
    for i, (n, (context, t)) in enumerate(rows, 1):
        table.append(f"| V{i} | …{md(context)}… | {n} | {link(key, t)} |")
    values = ", ".join(n for n, _ in rows)
    ids = ", ".join(f"V{i+1}" for i in range(len(rows)))
    spec = f'xychart-beta\n    title "{label(unit)}"\n    x-axis [{ids}]\n    bar [{values}]'
    return "\n".join(table) + "\n\n" + fence(spec)


def spread(items, n):
    if len(items) <= n:
        return items
    return [items[round(i*(len(items)-1)/(n-1))] for i in range(n)]


def evidence(text, claim):
    def keywords(s):
        return set(re.findall(r"[a-z]{4,}|[0-9]+", s.lower())) - {
            "about", "what", "from", "which", "with", "this", "that", "there", "have", "they", "into", "each"}
    terms = keywords(claim)
    sentences = [s for s in re.split(r"(?<=[.!?])\s+", text) if 5 <= len(s.split()) <= 45]
    if not terms or not sentences:
        return ""
    def score(s):
        return len(terms & keywords(s)) / (len(keywords(s)) + len(terms))
    best = max(sentences, key=score)
    return best if len(terms & keywords(best)) >= 2 else ""


def grounded(value, text):
    if value in text:
        return md(value)
    if "[Unverified]" in value:
        return "[Unverified] " + md(value.replace("[Unverified]", ""))
    return ("[Inference] " if not evidence(text, value) else "") + md(value)


def compose(title, key, chunks, answers):
    out = ["# " + md(title), f"[Watch video](https://youtu.be/{key}) · English study notes · Approximate timestamps",
           "> [Unverified] Based on captions only. Audio clarity and information shown only on screen could not be checked."]
    sources = {link(key, t): text for t, text in chunks}
    concepts, ideas, steps, reviews, processes = {}, [], [], [], []
    for i, (start, text) in enumerate(chunks):
        obj = answers[i] if i < len(answers) else {}
        source = link(key, start)
        if re.search(r'\b(inaudible|unintelligible|unclear audio)\b|\[\s*__+\s*\]', text, re.I):
            out.append(f"> [Unverified] Caption gap near {source}.")
        if not obj:
            out.append(f"> [Unverified] Only caption excerpts available near {source}.")
        term = obj.get("term")
        if term and obj.get("definition"):
            concept_key = term.casefold().removesuffix(" function")
            if concept_key not in concepts or len(obj["definition"]) < len(concepts[concept_key][1]):
                concepts[concept_key] = (term, obj["definition"], source)
        quotes = excerpt(text)["points"]
        ideas.append((obj.get("idea", quotes[0]), source))
        steps.append(f"{i+1}. {source} {grounded(obj.get('step', quotes[-1]), text)}")
        if obj.get('review') and obj.get('answer'):
            quote = evidence(text, obj['answer'])
            if quote:
                question = obj['review'].split("?")[0].strip() + "?"
                reviews.append(f"- [Inference] **{md(question)}** {md(obj['answer'])} {source}\n"
                               f"  - Caption check — “{md(quote)}”")
        if obj.get('process'):
            processes.append((obj['process'], source))
    bullets = spread(ideas, 5)
    for obj, (t, _) in zip(answers, chunks):
        for field in ("step", "definition", "answer"):
            if len(bullets) < 3 and obj.get(field):
                bullets.append((obj[field], link(key, t)))
    if len(bullets) < 3:
        bullets += [(s, link(key, t)) for t, text in chunks for s in excerpt(text)['points'] if s not in [b[0] for b in bullets]][:3-len(bullets)]
    if len(bullets) < 3:
        out.append("> [Unverified] Too little caption text for three distinct takeaways.")
    out += ["## Executive Summary", "\n".join(f"- {grounded(s, sources[ref])} {ref}" for s, ref in bullets)]
    out.append("## Core Concepts & Definitions")
    terms = list(concepts.values())
    out.append("\n".join(f"- **{md(t)}** — {grounded(d, sources[ref])} {ref}" for t, d, ref in terms) or
               "[Unverified] No reliable definitions could be extracted.")
    out += ["## Step-by-Step Breakdown", "\n".join(steps), "## Visuals"]
    if processes:
        labels, source = max(processes, key=lambda x: len(x[0]))
        out += [f"### Process map · {source}", "[Inference] Sequence reconstructed from the captions.", flow(labels)]
    else:
        out += ["### Review process", "[Inference] Suggested study sequence. No verified process was extracted.",
                flow(["Read the key ideas", "Check the source", "Answer review questions"])]
    if terms:
        out += ["### Concept map", "[Inference] Topics grouped for recall.", mindmap([t for t, _, _ in terms])]
    graph = comparison(chunks, key)
    if graph:
        out.append(graph)
    pitfall = "[Inference] **Pitfall to avoid** — "
    if len(terms) >= 2:
        pitfall += f"Do not confuse **{md(terms[0][0])}** with **{md(terms[1][0])}**. Explain the role of each before checking the definitions."
    else:
        pitfall += "Check the source before treating a specific example as a general rule."
    out += ["## Common Pitfalls & Exam/Review Takeaways", pitfall, "### Recall check",
            "\n".join(spread(reviews, 4)) or "- Revisit the linked captions and explain each step in your own words."]
    return "\n\n".join(out) + "\n"


def summary(title, key, captions):
    chunks = sections(captions)
    selected = spread(chunks, 18)
    notes = compose(title, key, selected, generate(selected))
    if len(chunks) > len(selected):
        notes = notes.replace("> [Unverified]", "> [Unverified] Long video sampled at 18 intervals.", 1)
    return notes
