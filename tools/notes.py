import json
import re
import subprocess
from collections import Counter
from html import escape
from pathlib import Path
from threading import Lock, Timer
if __package__:
    from .chapters import partition
else:
    from chapters import partition

TEACHER = Path(__file__).resolve().parents[1] / ".venv/teacher"

MODEL = Path(__file__).resolve().parents[1] / ".tmp/notes-v4"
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
    value = re.sub(r"\s*\([^)]*\)\s*$", "", value) if len(value.split())>7 else value
    value = value.replace(" & ", " and ")
    text = re.sub(r'[^\w ():/.,$%+−–-]', ' ', clean(value))
    words = text.strip(" .").split()[:7]
    while words and words[-1].lower() in {"in", "for", "to", "of", "a", "and", "per", "the", "with"}:
        words.pop()
    result = " ".join(words)
    if result.count("(")>result.count(")"):
        result = result.split("(")[0].strip()
    return result or "Review"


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
    if re.search(r"\b(universal truth|guarantees?|ensures?|always works)\b", sentence, re.I) and not re.search(r"\b(universal truth|guarantees?|ensures?|always works)\b",text,re.I):
        return False
    terms = re.findall(r"\b(?:each|every|all|single|always|never)\s+(?:one\s+)?([a-z]+)", sentence.lower())
    passages = re.split(r"(?<=[.!?])\s+", text.lower())
    for term in terms:
        if len(term) < 4:
            continue
        related = [p for p in passages if term.rstrip("s") in p]
        if re.search(r"\bhas\b", sentence.lower()):
            related = [p for p in related if re.search(r"\b(?:each|every|has)\b", p)]
        if not related:
            return False
        if not re.search(r"\b(?:has|have)\b",sentence.lower()):
            continue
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


def generate(chunks, progress=None, title="", headings=None):
    """Use whole-lesson context on MLX, with a bounded per-section fallback."""
    headings = headings or [""] * len(chunks)
    answers = [{} for _ in chunks]
    outline = [headings[i] for i in spread(list(range(len(headings))), 24) if headings[i]]
    with busy:
        for start in range(0, len(chunks), 9):
            batch = chunks[start:start+9]
            if (TEACHER / "model/model.safetensors").is_file() and (TEACHER / "bin/python").is_file():
                payload = dict(title=title, outline=outline, sections=[
                    dict(chapter=headings[start+i], passage=text, index=i+1)
                    for i, (_, text) in enumerate(batch)])
                try:
                    with subprocess.Popen([TEACHER / "bin/python", Path(__file__).with_name("teacher.py")],
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                            text=True) as proc:
                        watchdog = Timer(90+len(batch)*45, proc.kill)
                        watchdog.daemon = True
                        watchdog.start()
                        try:
                            proc.stdin.write(json.dumps(payload))
                            proc.stdin.close()
                            for line in proc.stdout:
                                try:
                                    item = json.loads(line.strip().rstrip(","))
                                except ValueError:
                                    continue
                                if not isinstance(item,dict):
                                    continue
                                n = item.get("index")
                                if type(n) is not int or not 1 <= n <= len(batch):
                                    continue
                                j = start+n-1
                                obj = decode(json.dumps(json.dumps(item)), chunks[j][1])
                                if item.get("aside") is True and is_aside(chunks[j][1]):
                                    obj["aside"] = True
                                answers[j] = obj
                                if progress:
                                    progress(sum(bool(x) for x in answers), len(chunks))
                        finally:
                            proc.wait()
                            watchdog.cancel()
                except OSError:
                    pass
            for i, (_, text) in enumerate(batch, start):
                if not answers[i].get("step") and not answers[i].get("aside") and MODEL.is_file():
                    context = f"Lesson: {title}\nChapter: {headings[i]}\nCurrent passage:\n{text}"
                    try:
                        result = subprocess.run([MODEL], input=json.dumps([context]), text=True,
                                                capture_output=True, timeout=70, check=True)
                        answers[i] = decode(result.stdout.strip(), text) or answers[i]
                    except (OSError, subprocess.SubprocessError):
                        pass
                if progress:
                    progress(max(i+1, sum(bool(x) for x in answers)), len(chunks))
    return answers


def is_aside(text):
    return bool(re.search(r"\b(sponsor|sponsored|patreon|patrons|subscribe|membership|link to join|link in the description|promo code|discount code)\b",text,re.I))


def lesson_sections(captions):
    pieces, headings = [], []
    for (begin, chapter), lines in partition(captions):
        text = " ".join(clean(line.text) for line in lines)
        if chapter and len(text)<=4200:
            parts = [(begin, text)]
        else:
            parts = sections(lines)
        for i, (start, passage) in enumerate(parts):
            pieces.append((begin if i == 0 else start, passage))
            headings.append(f"{chapter} · {i+1}/{len(parts)}" if chapter and len(parts)>1 else chapter)
    return pieces, headings


def heading(obj, text, used, index):
    candidate = clean(obj.get("term"))
    tokens = set(re.findall(r"[a-z]{3,}", text.lower()))
    for option in (candidate, clean(obj.get("idea")).rstrip(".")):
        if not option or len(option)>96 or option.casefold() in used:
            continue
        words = set(re.findall(r"[a-z]{3,}",option.lower()))
        if len(tokens & words)>=min(2,len(words)) and words:
            return option
    match = re.match(r"(?i)(chapter|lesson|part|section)\s+\d+\b",text)
    if match:
        return match[0]
    words = re.findall(r"\b[A-Za-z][A-Za-z-]{4,}\b",text)
    counts = Counter(w.lower() for w in words if w.lower() not in
                     {"hello","which","where","there","their","about","could","would","these","really","going","think","right","thing","things","because","should","something","actually","still","today","other","people","first","every"})
    return " · ".join(w.capitalize() for w,_ in counts.most_common(3)) or f"Section {index+1}"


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


def reconcile_names(answers, headings):
    # Use spellings supplied by chapter labels for clear dictation variants.
    names = set(re.findall(r"\b[A-Z][a-zA-Z]{4,}\b", " ".join(headings)))
    def skeleton(word):
        return re.sub("[aeiouh]", "", word.lower()).replace("j","g")
    def replace(match):
        word = match[0]
        if word in names or len(skeleton(word)) < 3:
            return word
        candidates = [name for name in names if skeleton(name)==skeleton(word)
                      and abs(len(name)-len(word)) <= 2 and
                      (word[0]==name[0] and len(skeleton(word))>=4 or word[-4:]==name[-4:])]
        return candidates[0] if len(candidates)==1 else word
    return [{field: re.sub(r"\b[A-Z][a-zA-Z]{4,}\b", replace, value) if isinstance(value,str)
             else value for field,value in item.items()} for item in answers]


def compose(title, key, chunks, answers, headings=None):
    headings = headings or [""] * len(chunks)
    answers = reconcile_names(answers, headings)
    used = set()
    core = []
    phases = []
    references = []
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
        topic = headings[i] or heading(obj, text, used, i)
        if topic.casefold() in used:
            topic += f" · {i+1}"
        used.add(topic.casefold())
        chapters.append((start, topic))
        sponsored = (i>0 and "sponsor" in chunks[i-1][1][-250:].lower() and is_aside(text))
        if obj.get("aside") or sponsored or ("link to join" in text.lower() and "community" in text.lower() and i==len(chunks)-1):
            references.append(f"- **{md(topic)}** · {source}")
            continue
        core.append((start, topic))
        if re.match(r"^(phase|step|stage)\s*\d+",topic,re.I):
            phases.append((start, topic.split("(")[0].strip()))
        quotes = excerpt(text)["points"]
        idea = obj.get("idea") or quotes[0]
        if len(idea.split()) <= 45:
            ideas.append((idea, source))
        lesson = [f"### {len(lessons)+1}. {md(topic)} · {source}"]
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
            if field == "step" and obj.get("step") and ("%" in value or " percent" in value):
                prefix = "**The speaker’s account** — " if not document else "**The document’s account** — "
            if field == "step" and obj.get("step") and headings[i]:
                sentences = re.split(r"(?<=[.!?])\s+(?=[A-Z])", value)
                if len(sentences) >= 4:
                    cut = len(sentences)//2
                    lesson.append(prefix + grounded(" ".join(sentences[:cut]),text))
                    lesson.append(grounded(" ".join(sentences[cut:]),text))
                    continue
            lesson.append(prefix + grounded(value, text))
        primary = text
        if i+1 < len(chunks):
            overlap = chunks[i+1][1][:450].rsplit(". ", 1)[0]
            if overlap and text.endswith(" " + overlap):
                primary = text[:-len(overlap)].strip()
        extra = [] if obj.get("step") else details(primary, lesson)
        if extra:
            lesson.extend([f"**Supporting details from the {source_name}**", "\n".join(extra)])
        lessons.append(lesson)
        if obj.get('review') and obj.get('step') and '?' in obj['review']:
            question = obj['review'].split("?")[0].strip() + "?"
            check = evidence(text, question + " " + obj.get("example", ""))
            answer = obj.get("answer")
            if answer and evidence(text, answer):
                reviews.append(f"- **{md(question)}** {source}\n  - {grounded(answer,text)}")
            elif check and not obj.get("idea"):
                reviews.append(f"- **{md(question)}** {source}\n  - Source clue — “{md(check)}”")
        process = obj.get("process", [])
        if len(set(process)) >= 3 and all(len(action.split()) >= 2 for action in process) and len(obj.get("step", "").split()) >= 35:
            # Show only operations with support in the captions, next to the explanation.
            if all(evidence(text, action) or action.lower() in text.lower()
                   or evidence(obj["step"], action) for action in process):
                processes.append((len(process), len(lessons)-1, process))
    if not lessons:
        lessons = [[f"### {md(name)} · {link(key, start)}"] for start,name in chapters]
    bullets = spread(ideas, 5)
    if 2 <= len(phases) <= 3:
        selected = {link(key,t) for t,_ in phases}
        if ideas:
            selected.update((ideas[0][1],ideas[-1][1]))
        bullets = [item for item in ideas if item[1] in selected][:5]
    idea_refs = {ref for _,ref in ideas}
    for obj, (t, _) in zip(answers, chunks):
        if link(key,t) not in idea_refs:
            continue
        for field in ("step", "definition", "answer"):
            if len(bullets) < 3 and obj.get(field) and obj[field] not in [s for s, _ in bullets]:
                bullets.append((obj[field], link(key, t)))
    if len(bullets) < 3:
        out.append("> [Unverified] Too little material for three distinct takeaways.")
    out += ["## Executive Summary", "\n".join(f"- {grounded(s, sources[ref])} {ref}" for s, ref in bullets)]
    out += [f"## How the {kind} unfolds", "[Inference] Main topics in order of appearance.", video_map(spread(core or chapters, 12), document)]
    out += ["## Core Concepts & Definitions", "### Step-by-Step Breakdown"]
    for first in range(0, len(lessons), 6):
        candidates = [p for p in processes if first <= p[1] < first+6]
        if candidates:
            _, index, actions = max(candidates, key=lambda p: p[0])
            lessons[index] += ["[Inference] How the steps fit together", flow(actions)]
    for lesson in lessons:
        out.extend(lesson)
    if references:
        out.extend(["### Additional segments · [Inference] Promotional material", "\n".join(references)])
    core_times = {x[0] for x in core}
    graph = comparison([(t,s) for t,s in chunks if t in core_times], key)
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
                for t, topic in (core or chapters))]
    return "\n\n".join(out) + "\n"


def summary(title, key, captions, progress=None):
    if key.startswith("pdf:"):
        chunks = [(p.start, p.text) for p in captions]
        headings = [""] * len(chunks)
    else:
        chunks, headings = lesson_sections(captions)
    if not chunks:
        raise ValueError("No readable captions")
    if progress:
        progress(0, len(chunks))
    answers = generate(chunks, progress, title, headings)
    return compose(title, key, chunks, answers, headings)
