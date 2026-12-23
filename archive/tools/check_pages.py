"""Offline rendering checks with a short clip and an oversized synthetic lecture."""
from io import BytesIO
from pathlib import Path
from pypdf import PdfReader
from app import print_pdf
from notes import compose

Path(".tmp").mkdir(exist_ok=True)
for count in (1, 430, 900):
    chunks = [(i*90, f"Topic {i} describes how the reservoir collects rainwater. " +
               "The valve releases stored water as the temperature increases. " * 12)
              for i in range(count)]
    answers = [dict(term=f"Reservoir {i}", definition="The reservoir temporarily stores water.",
                    step="The valve opens as the temperature increases. " * 12,
                    idea=f"Topic {i} explains the reservoir.") for i in range(count)]
    source = compose("How reservoirs work", "abcdefghijk", chunks, answers)
    data = print_pdf(source, markdown=True)
    Path(f".tmp/test-{count}.pdf").write_bytes(data)
    pages = PdfReader(BytesIO(data)).pages
    print(count, len(pages), flush=True)
    assert 3 <= len(pages) <= 200
    if count == 1:
        assert len(pages) == 3
    content = [p.extract_text() for p in pages]
    assert all(len(s.strip()) > 15 for s in content)
    text = " ".join(content)
    for i in range(count):
        assert f"{i+1}. Reservoir {i}" in text, i
