-- ─────────────────────────────────────────────
--  Supabase Schema — run this in Supabase SQL editor
-- ─────────────────────────────────────────────

-- Quiz sessions (one per day)
CREATE TABLE quiz_sessions (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    date        DATE NOT NULL,
    created_at  TIMESTAMP DEFAULT NOW()
);

-- Individual questions generated each day
CREATE TABLE questions (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id      UUID REFERENCES quiz_sessions(id),
    category        TEXT NOT NULL,
    question_text   TEXT NOT NULL,
    option_a        TEXT,
    option_b        TEXT,
    option_c        TEXT,
    option_d        TEXT,
    correct_answer  TEXT NOT NULL,   -- 'A', 'B', 'C', or 'D'
    news_headline   TEXT,            -- source headline
    created_at      TIMESTAMP DEFAULT NOW()
);

-- User answers per question
CREATE TABLE user_answers (
    id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id   UUID REFERENCES quiz_sessions(id),
    question_id  UUID REFERENCES questions(id),
    user_answer  TEXT,               -- 'A', 'B', 'C', or 'D'
    is_correct   BOOLEAN,
    answered_at  TIMESTAMP DEFAULT NOW()
);

-- Daily score summary
CREATE TABLE daily_scores (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id      UUID REFERENCES quiz_sessions(id),
    date            DATE NOT NULL,
    total_questions INT,
    correct_answers INT,
    score_percent   FLOAT,
    category_scores JSONB,           -- { "DEFENCE": 80, "SPORTS": 60, ... }
    created_at      TIMESTAMP DEFAULT NOW()
);

-- 3-day performance reports
CREATE TABLE reports (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    report_date     DATE NOT NULL,
    from_date       DATE NOT NULL,
    to_date         DATE NOT NULL,
    overall_score   FLOAT,
    best_category   TEXT,
    worst_category  TEXT,
    trend           TEXT,            -- 'improving', 'declining', 'stable'
    report_text     TEXT,            -- full report sent to Telegram
    created_at      TIMESTAMP DEFAULT NOW()
);
