"""
PYQ Ingestion Pipeline
─────────────────────
1. Load PDFs from data/pyqs/
2. Extract text using PyMuPDF
3. Parse individual questions
4. Chunk and embed
5. Store in ChromaDB
"""

import os
import re
import fitz  # PyMuPDF
from pathlib import Path


DATA_DIR = Path(__file__).parent.parent / "data" / "pyqs"


def load_pdf_text(pdf_path: str) -> str:
    """Extract raw text from a PDF file."""
    doc = fitz.open(pdf_path)
    full_text = ""
    for page in doc:
        full_text += page.get_text()
    doc.close()
    return full_text


def parse_questions(raw_text: str) -> list[dict]:
    """
    Parse MCQ questions from extracted PDF text.
    Expects format:
        1. Question text
        (a) Option A
        (b) Option B
        (c) Option C
        (d) Option D
        Answer: (a)
    Returns list of dicts with keys: question, options, answer, raw_text
    """
    questions = []

    # Split by question numbers: 1. 2. 3. etc.
    blocks = re.split(r'\n\s*\d+[\.\)]\s+', raw_text)

    for block in blocks:
        block = block.strip()
        if not block:
            continue

        # Extract options
        option_pattern = r'\(([abcdABCD])\)\s*(.*?)(?=\([abcdABCD]\)|Answer:|$)'
        options_found = re.findall(option_pattern, block, re.DOTALL)

        # Extract answer
        answer_match = re.search(r'[Aa]ns(?:wer)?[\s:\.]+\(?([abcdABCD])\)?', block)
        answer = answer_match.group(1).upper() if answer_match else None

        # Question text is everything before the first option
        q_text_match = re.split(r'\([abcdABCD]\)', block)
        question_text = q_text_match[0].strip() if q_text_match else block[:200]

        if question_text and len(options_found) >= 2:
            questions.append({
                "question": question_text,
                "options": {opt[0].upper(): opt[1].strip() for opt in options_found},
                "answer": answer,
                "raw_text": block[:500]  # keep raw for embedding
            })

    return questions


def load_all_pyqs() -> list[dict]:
    """Load and parse all PDFs from data/pyqs/."""
    all_questions = []

    pdf_files = list(DATA_DIR.glob("*.pdf"))
    if not pdf_files:
        print(f"[PYQ Loader] No PDFs found in {DATA_DIR}")
        return []

    for pdf_path in pdf_files:
        print(f"[PYQ Loader] Processing: {pdf_path.name}")
        raw_text = load_pdf_text(str(pdf_path))
        questions = parse_questions(raw_text)
        print(f"[PYQ Loader] Found {len(questions)} questions in {pdf_path.name}")
        all_questions.extend(questions)

    print(f"[PYQ Loader] Total questions loaded: {len(all_questions)}")
    return all_questions


if __name__ == "__main__":
    questions = load_all_pyqs()
    if questions:
        print("\nSample question:")
        print(questions[0])
