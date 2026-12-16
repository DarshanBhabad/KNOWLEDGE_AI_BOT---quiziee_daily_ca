"""
Quiz Generator Agent
────────────────────
Takes news articles + RAG-retrieved PYQ examples
→ generates AFCAT-style MCQ questions using Groq LLM
"""

import json
from groq import Groq
from ingestion.embedder import retrieve_similar_pyqs
from config import GROQ_API_KEY, GROQ_MODEL, CATEGORIES

client = Groq(api_key=GROQ_API_KEY)


SYSTEM_PROMPT = """You are an expert quiz maker for AFCAT (Air Force Common Admission Test).
Your job is to create high-quality MCQ questions based on recent news articles.
You will be given:
1. A news article (headline + summary)
2. Example questions from previous AFCAT exams (for style reference)

Rules:
- Questions must be factual and directly based on the news
- 4 options (A, B, C, D) — only one correct
- Options should be plausible (not obviously wrong)
- Match the style and difficulty of the PYQ examples provided
- Output ONLY valid JSON, no extra text
"""


def build_prompt(article: dict, pyq_examples: list[dict], num_questions: int = 2) -> str:
    examples_text = ""
    for i, ex in enumerate(pyq_examples, 1):
        examples_text += f"\nExample {i}:\n{ex['raw_text']}\n"

    return f"""
NEWS ARTICLE:
Headline: {article['title']}
Summary: {article['description']}
Source: {article['source']}

AFCAT EXAMPLE QUESTIONS (use these as style reference):
{examples_text if examples_text else "No examples available — use standard AFCAT MCQ style."}

Generate {num_questions} MCQ question(s) based on this news article.

Return ONLY a JSON array in this exact format:
[
  {{
    "question": "question text here",
    "option_a": "option text",
    "option_b": "option text",
    "option_c": "option text",
    "option_d": "option text",
    "correct_answer": "A",
    "news_headline": "{article['title']}"
  }}
]
"""


def generate_questions_for_article(
    article: dict,
    session_id: str,
    num_questions: int = 2
) -> list[dict]:
    """Generate MCQ questions for a single article using RAG + Groq."""

    # RAG: retrieve similar PYQs based on the headline
    query = f"{article['title']} {article['description']}"
    pyq_examples = retrieve_similar_pyqs(query, n_results=3)

    prompt = build_prompt(article, pyq_examples, num_questions)

    try:
        response = client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user",   "content": prompt}
            ],
            temperature=0.4,
            max_tokens=1024
        )

        raw = response.choices[0].message.content.strip()

        # Parse JSON response
        questions = json.loads(raw)

        # Attach session and category metadata
        for q in questions:
            q["session_id"] = session_id
            q["category"]   = article["category"]

        return questions

    except json.JSONDecodeError as e:
        print(f"[Quiz Generator] JSON parse error for '{article['title']}': {e}")
        return []
    except Exception as e:
        print(f"[Quiz Generator] Error: {e}")
        return []


def generate_all_questions(all_news: dict, session_id: str) -> list[dict]:
    """
    Generate questions for all categories.
    Respects per-category question count from config.
    """
    all_questions = []

    for category_key, articles in all_news.items():
        if not articles:
            continue

        target_count = CATEGORIES[category_key]["num_questions"]
        label        = CATEGORIES[category_key]["label"]

        # Distribute questions across articles
        # e.g. 10 questions from 5 articles = 2 per article
        per_article = max(1, target_count // len(articles))

        print(f"[Quiz Generator] Generating for {label} ({target_count} questions)...")

        for article in articles:
            questions = generate_questions_for_article(article, session_id, per_article)
            all_questions.extend(questions)

            if len([q for q in all_questions if q["category"] == category_key]) >= target_count:
                break  # enough questions for this category

    print(f"[Quiz Generator] Total questions generated: {len(all_questions)}")
    return all_questions


if __name__ == "__main__":
    # Quick test
    test_article = {
        "category":    "DEFENCE_MILITARY",
        "title":       "India successfully tests BrahMos missile from INS Chennai",
        "description": "The Indian Navy successfully test-fired the BrahMos supersonic cruise missile from INS Chennai in the Bay of Bengal.",
        "source":      "The Hindu"
    }
    questions = generate_questions_for_article(test_article, session_id="test-session-1")
    for q in questions:
        print(json.dumps(q, indent=2))
