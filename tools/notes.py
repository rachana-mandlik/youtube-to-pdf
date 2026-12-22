import json
import re
import subprocess
from collections import Counter
from html import escape
from pathlib import Path
from threading import Lock

MODEL = Path(__file__).resolve().parents[1] / ".tmp/notes-v3"
busy = Lock()


def sections(captions):
    parts = []
    size = 0
    for line in captions:
        text = " ".join(line.text.split())
        if not text:
            continue
        if not parts or size + len(text) > 3200 or line.start - parts[-1][0] >= 150 or (size > 1850 and parts[-1][1][-1].endswith((".", "!", "?"))):
            parts.append((int(line.start), []))
            size = 0
        parts[-1][1].append(text)
        size += len(text) + 1
    # Carry the start of the next passage across the boundary so definitions
    # and examples are not cut off just as the speaker explains the outcome.
    chunks = [(t, " ".join(lines)) for t, lines in parts]
    return [(t, (text + " " + (chunks[i+1][1][:450].rsplit(". ", 1)[0]
                              if i+1 < len(chunks) else "")).strip())
            for i, (t, text) in enumerate(chunks)]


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
    words = text.strip(" .").split()[:7]
    while words and words[-1].lower() in {"in", "for", "to", "of", "a", "and", "per", "the", "with"}:
        words.pop()
    return " ".join(words) or "Review"


def link(key, start):
    if key.startswith("pdf:"):
        return f"Page {start}"
    if key.startswith("audio:"):
        return f"{start//60:02}:{start%60:02}"
    return f"[{start//60:02}:{start%60:02}](https://youtu.be/{key}?t={start})"


def numbers(text):
    return set(re.findall(r"\d+(?:\.\d+)?", text.replace(",", "")))


def supported(sentence, text):
    # Check universal claims and quantities against a nearby source passage.
    terms = re.findall(r"\b(?:each|every|all|single|only|always|never)\s+(?:one\s+)?([a-z]+)", sentence.lower())
    passages = re.split(r"(?<=[.!?])\s+", text.lower())
    for term in terms:
        if len(term) < 4:
            continue
        related = [p for p in passages if term.rstrip("s") in p]
        if re.search(r"\bhas\b", sentence.lower()):
            related = [p for p in related if re.search(r"\b(?:each|every|has)\b", p)]
        if not related:
            return False
        objects = set(re.findall(r"\b[a-z]{4,}\b", sentence.lower())) - {
            term, "each", "every", "with", "that", "this", "from", "only", "single", "have"}
        matched = sum(any(word.rstrip("s") in p for p in related) for word in objects)
        threshold = 1 if re.search(r"\bhas\b", sentence.lower()) else 0.5
        if objects and matched / len(objects) < threshold:
            return False
    return True


def decode(line, text):
    try:
        obj = json.loads(json.loads(line))
        if not isinstance(obj, dict):
            return {}
    except (ValueError, TypeError):
        return {}
    fields = {}
    for field in ("term", "definition", "idea", "step", "example", "review", "answer"):
        value = clean(obj.get(field))
        if field == "step":
            sentences = re.split(r"(?<=[.!?])\s+", value)
            value = " ".join(sentence for sentence in sentences
                             if numbers(sentence) <= numbers(text)
                             and supported(sentence, text))
        if value and len(value) < 1250 and numbers(value) <= numbers(text):
            fields[field] = value
    steps = obj.get("process")
    if isinstance(steps, list) and 2 <= len(steps) <= 4 and all(
            clean(s) and len(s.split()) <= 7 and numbers(s) <= numbers(text) for s in steps):
        fields["process"] = steps
    return fields


def generate(chunks, progress=None):
    if not MODEL.is_file():
        return []
    answers = []
    with busy:
        for i in range(0, len(chunks), 3):
            batch = chunks[i:i+3]
            try:
                result = subprocess.run([MODEL], input=json.dumps([s for _, s in batch]),
                                        text=True, capture_output=True, timeout=240, check=True)
                lines = result.stdout.splitlines()
            except (OSError, subprocess.SubprocessError):
                lines = []
            if len(lines) != len(batch):
                lines = ["null"] * len(batch)
            answers.extend(decode(line, s) for line, (_, s) in zip(lines, batch))
            if progress:
                progress(len(answers), len(chunks))
    return answers


def fence(source):
    return "```mermaid\n" + source + "\n```"


def flow(labels):
    nodes = [f'P{i}["{label(text)}"]' for i, text in enumerate(labels)]
    return fence("flowchart TD\n    " + " --> ".join(nodes))


NUMBER = r'(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?'


def comparison(chunks, key):
    # A range (0 to 1), a list of counts or two unrelated amounts are not a trend.
    pattern = re.compile(
        rf'\b(?:rose|grew|climbed|increased|jumped|fell|declined|decreased|dropped|improved|reduced)'
        rf'\s+from\s+([$€£]?)({NUMBER})\s*(%|percent|ms|seconds?|minutes?|hours?|days?|years?|kg|km)?'
        rf'\s+to\s+([$€£]?)({NUMBER})\s*(%|percent|ms|seconds?|minutes?|hours?|days?|years?|kg|km)?(?=\s|[.,!?;]|$)', re.I)
    for start, text in chunks:
        for sentence in re.split(r"(?<=[.!?])\s+", text):
            match = pattern.search(sentence)
            if not match or len(sentence) > 250 or re.search(r'\b(?:if|might|could|would|not|never)\b', sentence, re.I):
                continue
            c1, a, u1, c2, b, u2 = match.groups()
            unit = c2 or u2
            if not unit or c1 != c2 or (u1 and u1.lower() != (u2 or '').lower()):
                continue
            if re.search(r'^(?:\s+)(?:thousand|million|billion|trillion)\b', sentence[match.end():], re.I):
                continue
            a, b = a.replace(',', ''), b.replace(',', '')
            if max(len(a), len(b)) > 12 or float(a) == float(b):
                continue
            spec = f'xychart-beta\n    title "Change ({label(unit)})"\n    x-axis [Before, After]\n    bar [{a}, {b}]'
            return (f"### Change over time · {link(key, start)}\n\n“{md(sentence)}”\n\n"
                    f"| Before ({md(unit)}) | After ({md(unit)}) |\n| ---: | ---: |\n| {a} | {b} |\n\n" + fence(spec))
    return ""


def video_map(chapters, document=False):
    # Preserve the order of the video, including its ending. Split long maps for print.
    blocks = []
    count = (len(chapters) + 5) // 6
    for i in range(count):
        group = chapters[i*len(chapters)//count:(i+1)*len(chapters)//count]
        blocks.append(flow([f"Page {t} {topic}" if document else f"{t//60:02}:{t%60:02} {topic}" for t, topic in group]))
    return "\n\n".join(blocks)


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


def details(text, lesson):
    """Select additional evidence from successive parts of the passage."""
    sentences = re.split(r"(?<=[.!?])\s+", text)
    if len(sentences) < 3:
        return []
    used = " ".join(lesson).lower()
    result = []
    groups = min(3, max(1, len(sentences) // 4))
    for i in range(groups):
        block = sentences[i*len(sentences)//groups:(i+1)*len(sentences)//groups]
        choices = [s for s in block if 8 <= len(s.split()) <= 48 and md(s).lower() not in used
                   and not re.search(r"subscribe|sponsor|like and share|thank you for watching", s, re.I)]
        if not choices:
            continue
        def score(s):
            terms = set(re.findall(r"\b[a-z]{5,}\b", s.lower()))
            novel = sum(word not in used for word in terms)
            return novel / len(s.split())**0.5 + bool(re.search(
                r"\d|\b(because|therefore|means|example|instead|unless|however|depends)\b", s, re.I))
        best = max(choices, key=score)
        if score(best) > 0:
            result.append(f"- “{md(best)}”")
            used += " " + md(best).lower()
    return result


def compose(title, key, chunks, answers):
    out = ["# " + md(title), f"[Watch video](https://youtu.be/{key}) · English study notes · Approximate timestamps",
           "> [Unverified] Based on captions. Audio and on-screen details could not be checked independently."]
    document = key.startswith("pdf:")
    audio = key.startswith("audio:")
    if document:
        out[1:] = ["Imported PDF · English study notes · PDF page numbers",
                   "> [Unverified] Based on extracted text. Images and scanned pages are not interpreted."]
    elif audio:
        out[1:] = ["Audio recording · English study notes · Approximate timestamps",
                   "> [Unverified] Automatic speech recognition may miss or mishear words."]
    kind = "document" if document else "recording" if audio else "video"
    source_name = "document" if document else "transcript" if audio else "captions"
    sources = {}
    for t, text in chunks:
        ref = link(key, t)
        sources[ref] = sources.get(ref, "") + " " + text
    chapters, ideas, lessons, reviews, processes = [], [], [], [], []
    for i, (start, text) in enumerate(chunks):
        obj = answers[i] if i < len(answers) else {}
        source = link(key, start)
        topic = obj.get("term") or " ".join(text.split()[:5])
        chapters.append((start, topic))
        quotes = excerpt(text)["points"]
        ideas.append((obj.get("idea", quotes[0]), source))
        lesson = [f"### {i+1}. {md(topic)} · {source}"]
        if re.search(r'\b(inaudible|unintelligible|unclear audio)\b|\[\s*__+\s*\]', text, re.I):
            lesson.append("> [Unverified] The source marks a gap in this passage.")
        if not obj.get("step"):
            lesson.append("> [Unverified] No reliable explanation was generated. Source excerpt follows.")
        seen = set()
        for field, prefix in (("definition", ""), ("step", "**How it works** — "), ("example", "**Example from the video** — ")):
            value = obj.get(field, quotes[-1] if field == "step" else "")
            if not value or value.casefold() in seen:
                continue
            if field == "example":
                # Copy the actual source sentence even when the model paraphrased it.
                quote = evidence(text, value)
                if quote and quote not in seen and len(quote.split()) >= 7:
                    lesson.append(f"**In the {kind}** — “{md(quote)}”")
                continue
            seen.add(value.casefold())
            lesson.append(prefix + grounded(value, text))
        primary = text
        if i+1 < len(chunks):
            overlap = chunks[i+1][1][:450].rsplit(". ", 1)[0]
            if overlap and text.endswith(" " + overlap):
                primary = text[:-len(overlap)].strip()
        extra = details(primary, lesson)
        if extra:
            lesson.extend([f"**Supporting details from the {source_name}**", "\n".join(extra)])
        lessons.append(lesson)
        if obj.get('review') and obj.get('step') and '?' in obj['review']:
            question = obj['review'].split("?")[0].strip() + "?"
            check = evidence(text, question + " " + obj.get("example", ""))
            if check:
                reviews.append(f"- **{md(question)}** {source}\n  - Source clue — “{md(check)}”")
        process = obj.get("process", [])
        if len(set(process)) >= 3 and all(len(action.split()) >= 2 for action in process) and len(obj.get("step", "").split()) >= 35:
            # Show only operations with support in the captions, next to the explanation.
            if all(evidence(text, action) or action.lower() in text.lower()
                   or evidence(obj["step"], action) for action in process):
                processes.append((len(process), i, process))
    bullets = spread(ideas, 5)
    for obj, (t, _) in zip(answers, chunks):
        for field in ("step", "definition", "answer"):
            if len(bullets) < 3 and obj.get(field) and obj[field] not in [s for s, _ in bullets]:
                bullets.append((obj[field], link(key, t)))
    if len(bullets) < 3:
        out.append("> [Unverified] Too little material for three distinct takeaways.")
    out += ["## Executive Summary", "\n".join(f"- {grounded(s, sources[ref])} {ref}" for s, ref in bullets)]
    out += [f"## How the {kind} unfolds", "[Inference] Arrows follow the order of the lesson.", video_map(spread(chapters, 12), document)]
    out += ["## Core Concepts & Definitions", "### Step-by-Step Breakdown"]
    for first in range(0, len(lessons), 6):
        candidates = [p for p in processes if first <= p[1] < first+6]
        if candidates:
            _, index, actions = max(candidates, key=lambda p: p[0])
            lessons[index] += ["[Inference] How the steps fit together", flow(actions)]
    for lesson in lessons:
        out.extend(lesson)
    graph = comparison(chunks, key)
    if graph:
        out.append(graph)
    out.append("## Common Pitfalls & Exam/Review Takeaways")
    distinctions = []
    for t, text in chunks:
        for sentence in re.split(r"(?<=[.!?])\s+", text):
            if 7 <= len(sentence.split()) <= 35 and re.search(r"\b(?:common mistake|misconception|not to be confused|be careful|keep in mind|mistake to|doesn't mean|does not mean)\b", sentence, re.I):
                distinctions.append(f"“{md(sentence)}” {link(key,t)}")
    if distinctions:
        out.extend(distinctions[:2])
    out += ["[Inference] Explain each answer in your own words, then check the source passage.",
            "\n".join(reviews) or "\n".join(
                f"- How would you explain **{md(topic)}** in your own words? {link(key,t)}"
                for t, topic in chapters)]
    return "\n\n".join(out) + "\n"


def summary(title, key, captions, progress=None):
    chunks = [(p.start, p.text) for p in captions] if key.startswith("pdf:") else sections(captions)
    if not chunks:
        raise ValueError("No readable captions")
    if progress:
        progress(0, len(chunks))
    return compose(title, key, chunks, generate(chunks, progress))
