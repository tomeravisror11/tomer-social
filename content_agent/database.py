import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Optional

from models import Post, PostStatus

DB_PATH = Path(__file__).parent / "crm.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS posts (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    topic        TEXT    NOT NULL,
    platform     TEXT    NOT NULL,
    content      TEXT    NOT NULL,
    status       TEXT    NOT NULL DEFAULT 'draft',
    brand_name   TEXT    NOT NULL DEFAULT '',
    created_at   TEXT    NOT NULL,
    scheduled_at TEXT,
    published_at TEXT
);

CREATE TABLE IF NOT EXISTS research_reports (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    industry         TEXT    NOT NULL,
    topic            TEXT    NOT NULL,
    target_audience  TEXT    NOT NULL,
    competitors      TEXT    NOT NULL DEFAULT '[]',
    platforms        TEXT    NOT NULL DEFAULT '[]',
    trends           TEXT    NOT NULL DEFAULT '[]',
    content_ideas    TEXT    NOT NULL DEFAULT '[]',
    platform_strategies TEXT NOT NULL DEFAULT '[]',
    summary          TEXT    NOT NULL DEFAULT '',
    created_at       TEXT    NOT NULL
);

CREATE TABLE IF NOT EXISTS seo_reports (
    id                   INTEGER PRIMARY KEY AUTOINCREMENT,
    topic                TEXT    NOT NULL,
    industry             TEXT    NOT NULL,
    platforms            TEXT    NOT NULL DEFAULT '[]',
    hashtag_sets         TEXT    NOT NULL DEFAULT '[]',
    seo_recommendations  TEXT    NOT NULL DEFAULT '[]',
    trending_keywords    TEXT    NOT NULL DEFAULT '[]',
    summary              TEXT    NOT NULL DEFAULT '',
    created_at           TEXT    NOT NULL
);

CREATE TABLE IF NOT EXISTS brand_config (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    brand_name      TEXT    NOT NULL,
    industry        TEXT    NOT NULL DEFAULT '',
    tone            TEXT    NOT NULL DEFAULT '',
    target_audience TEXT    NOT NULL DEFAULT '',
    key_values      TEXT    NOT NULL DEFAULT '[]',
    language        TEXT    NOT NULL DEFAULT 'Hebrew',
    avoid           TEXT    NOT NULL DEFAULT '[]',
    updated_at      TEXT    NOT NULL
);

CREATE TABLE IF NOT EXISTS post_metrics (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    post_id      INTEGER NOT NULL,
    platform     TEXT    NOT NULL,
    topic        TEXT    NOT NULL DEFAULT '',
    views        INTEGER NOT NULL DEFAULT 0,
    likes        INTEGER NOT NULL DEFAULT 0,
    comments     INTEGER NOT NULL DEFAULT 0,
    shares       INTEGER NOT NULL DEFAULT 0,
    saves        INTEGER NOT NULL DEFAULT 0,
    clicks       INTEGER NOT NULL DEFAULT 0,
    recorded_at  TEXT    NOT NULL
);

CREATE TABLE IF NOT EXISTS audit_log (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    entity_type  TEXT    NOT NULL,
    entity_id    INTEGER,
    action       TEXT    NOT NULL,
    actor        TEXT    NOT NULL DEFAULT 'system',
    details      TEXT    NOT NULL DEFAULT '',
    timestamp    TEXT    NOT NULL
);

CREATE TABLE IF NOT EXISTS planner_reports (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    feature_name      TEXT    NOT NULL,
    objective         TEXT    NOT NULL DEFAULT '',
    complexity        TEXT    NOT NULL DEFAULT 'medium',
    phases            TEXT    NOT NULL DEFAULT '[]',
    agent_tasks       TEXT    NOT NULL DEFAULT '[]',
    files_to_create   TEXT    NOT NULL DEFAULT '[]',
    files_to_modify   TEXT    NOT NULL DEFAULT '[]',
    db_changes        TEXT    NOT NULL DEFAULT '[]',
    security_notes    TEXT    NOT NULL DEFAULT '[]',
    success_criteria  TEXT    NOT NULL DEFAULT '[]',
    summary           TEXT    NOT NULL DEFAULT '',
    created_at        TEXT    NOT NULL
);
"""


@contextmanager
def _conn():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    try:
        yield con
        con.commit()
    finally:
        con.close()


def init_db():
    with _conn() as con:
        con.executescript(SCHEMA)


def _row_to_post(row: sqlite3.Row) -> Post:
    def _dt(val):
        return datetime.fromisoformat(val) if val else None

    return Post(
        id=row["id"],
        topic=row["topic"],
        platform=row["platform"],
        content=row["content"],
        status=PostStatus(row["status"]),
        brand_name=row["brand_name"],
        created_at=datetime.fromisoformat(row["created_at"]),
        scheduled_at=_dt(row["scheduled_at"]),
        published_at=_dt(row["published_at"]),
    )


def insert_post(
    topic: str,
    platform: str,
    content: str,
    brand_name: str = "",
    status: PostStatus = PostStatus.DRAFT,
    scheduled_at: Optional[datetime] = None,
) -> Post:
    now = datetime.now()
    with _conn() as con:
        cur = con.execute(
            """INSERT INTO posts (topic, platform, content, status, brand_name, created_at, scheduled_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (
                topic,
                platform,
                content,
                status.value,
                brand_name,
                now.isoformat(),
                scheduled_at.isoformat() if scheduled_at else None,
            ),
        )
        return get_post(cur.lastrowid)


def get_post(post_id: int) -> Optional[Post]:
    with _conn() as con:
        row = con.execute("SELECT * FROM posts WHERE id = ?", (post_id,)).fetchone()
    return _row_to_post(row) if row else None


def list_posts(
    status: Optional[PostStatus] = None,
    platform: Optional[str] = None,
    brand_name: Optional[str] = None,
    scheduled_date: Optional[datetime] = None,
) -> list[Post]:
    query = "SELECT * FROM posts WHERE 1=1"
    params: list = []

    if status:
        query += " AND status = ?"
        params.append(status.value)
    if platform:
        query += " AND platform = ?"
        params.append(platform)
    if brand_name:
        query += " AND brand_name = ?"
        params.append(brand_name)
    if scheduled_date:
        day = scheduled_date.strftime("%Y-%m-%d")
        query += " AND scheduled_at LIKE ?"
        params.append(f"{day}%")

    query += " ORDER BY COALESCE(scheduled_at, created_at) ASC"

    with _conn() as con:
        rows = con.execute(query, params).fetchall()
    return [_row_to_post(r) for r in rows]


def update_status(post_id: int, status: PostStatus, published_at: Optional[datetime] = None) -> Optional[Post]:
    with _conn() as con:
        con.execute(
            "UPDATE posts SET status = ?, published_at = ? WHERE id = ?",
            (status.value, published_at.isoformat() if published_at else None, post_id),
        )
    return get_post(post_id)


def schedule_post(post_id: int, scheduled_at: datetime) -> Optional[Post]:
    with _conn() as con:
        con.execute(
            "UPDATE posts SET status = 'scheduled', scheduled_at = ? WHERE id = ?",
            (scheduled_at.isoformat(), post_id),
        )
    return get_post(post_id)


def delete_post(post_id: int) -> bool:
    with _conn() as con:
        cur = con.execute("DELETE FROM posts WHERE id = ?", (post_id,))
    return cur.rowcount > 0


def insert_research_report(report) -> int:
    """Save a ResearchReport to DB. Returns the new row id."""
    from dataclasses import asdict
    now = report.created_at.isoformat()
    with _conn() as con:
        cur = con.execute(
            """INSERT INTO research_reports
               (industry, topic, target_audience, competitors, platforms,
                trends, content_ideas, platform_strategies, summary, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                report.industry,
                report.topic,
                report.target_audience,
                json.dumps(report.competitors, ensure_ascii=False),
                json.dumps(report.platforms, ensure_ascii=False),
                json.dumps([asdict(t) for t in report.trends], ensure_ascii=False),
                json.dumps([asdict(i) for i in report.content_ideas], ensure_ascii=False),
                json.dumps([asdict(s) for s in report.platform_strategies], ensure_ascii=False),
                report.summary,
                now,
            ),
        )
    return cur.lastrowid


def list_research_reports() -> list[dict]:
    with _conn() as con:
        rows = con.execute(
            "SELECT id, industry, topic, target_audience, created_at FROM research_reports ORDER BY created_at DESC"
        ).fetchall()
    return [dict(r) for r in rows]


def get_research_report(report_id: int):
    """Returns raw dict with all JSON fields parsed. Caller reconstructs the dataclass."""
    with _conn() as con:
        row = con.execute("SELECT * FROM research_reports WHERE id = ?", (report_id,)).fetchone()
    if not row:
        return None
    d = dict(row)
    for field in ("competitors", "platforms", "trends", "content_ideas", "platform_strategies"):
        d[field] = json.loads(d[field])
    d["created_at"] = datetime.fromisoformat(d["created_at"])
    return d


def insert_seo_report(report) -> int:
    """Save a SEOReport to DB. Returns the new row id."""
    from dataclasses import asdict
    with _conn() as con:
        cur = con.execute(
            """INSERT INTO seo_reports
               (topic, industry, platforms, hashtag_sets, seo_recommendations,
                trending_keywords, summary, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                report.topic,
                report.industry,
                json.dumps(report.platforms, ensure_ascii=False),
                json.dumps([asdict(h) for h in report.hashtag_sets], ensure_ascii=False),
                json.dumps([asdict(r) for r in report.seo_recommendations], ensure_ascii=False),
                json.dumps(report.trending_keywords, ensure_ascii=False),
                report.summary,
                report.created_at.isoformat(),
            ),
        )
    return cur.lastrowid


def list_seo_reports() -> list[dict]:
    with _conn() as con:
        rows = con.execute(
            "SELECT id, topic, industry, created_at FROM seo_reports ORDER BY created_at DESC"
        ).fetchall()
    return [dict(r) for r in rows]


def get_seo_report(report_id: int) -> Optional[dict]:
    with _conn() as con:
        row = con.execute("SELECT * FROM seo_reports WHERE id = ?", (report_id,)).fetchone()
    if not row:
        return None
    d = dict(row)
    for field in ("platforms", "hashtag_sets", "seo_recommendations", "trending_keywords"):
        d[field] = json.loads(d[field])
    d["created_at"] = datetime.fromisoformat(d["created_at"])
    return d


def posts_by_month(year: int, month: int) -> dict[str, list[Post]]:
    prefix = f"{year:04d}-{month:02d}"
    with _conn() as con:
        rows = con.execute(
            "SELECT * FROM posts WHERE scheduled_at LIKE ? ORDER BY scheduled_at ASC",
            (f"{prefix}%",),
        ).fetchall()
    calendar: dict[str, list[Post]] = {}
    for row in rows:
        post = _row_to_post(row)
        day = post.scheduled_at.strftime("%Y-%m-%d")
        calendar.setdefault(day, []).append(post)
    return calendar


# ── Audit log ────────────────────────────────────────────────────────────────

def log_action(
    entity_type: str,
    action: str,
    details: str = "",
    entity_id: Optional[int] = None,
    actor: str = "system",
) -> None:
    with _conn() as con:
        con.execute(
            "INSERT INTO audit_log (entity_type, entity_id, action, actor, details, timestamp) VALUES (?,?,?,?,?,?)",
            (entity_type, entity_id, action, actor, details, datetime.now().isoformat()),
        )


def get_audit_log(limit: int = 50, entity_type: Optional[str] = None) -> list[dict]:
    query = "SELECT * FROM audit_log"
    params: list = []
    if entity_type:
        query += " WHERE entity_type = ?"
        params.append(entity_type)
    query += " ORDER BY timestamp DESC LIMIT ?"
    params.append(limit)
    with _conn() as con:
        rows = con.execute(query, params).fetchall()
    result = []
    for r in rows:
        d = dict(r)
        d["timestamp"] = datetime.fromisoformat(d["timestamp"])
        result.append(d)
    return result


def get_system_stats() -> dict:
    with _conn() as con:
        total_posts = con.execute("SELECT COUNT(*) FROM posts").fetchone()[0]
        published = con.execute("SELECT COUNT(*) FROM posts WHERE status='published'").fetchone()[0]
        failed = con.execute("SELECT COUNT(*) FROM posts WHERE status='failed'").fetchone()[0]
        research = con.execute("SELECT COUNT(*) FROM research_reports").fetchone()[0]
        seo = con.execute("SELECT COUNT(*) FROM seo_reports").fetchone()[0]
    return {
        "total_posts": total_posts,
        "published_posts": published,
        "failed_posts": failed,
        "total_research_reports": research,
        "total_seo_reports": seo,
    }


# ── Post metrics ──────────────────────────────────────────────────────────────

def upsert_metrics(
    post_id: int,
    views: int = 0,
    likes: int = 0,
    comments: int = 0,
    shares: int = 0,
    saves: int = 0,
    clicks: int = 0,
) -> int:
    post = get_post(post_id)
    if not post:
        raise ValueError(f"Post #{post_id} not found.")
    now = datetime.now().isoformat()
    with _conn() as con:
        existing = con.execute(
            "SELECT id FROM post_metrics WHERE post_id = ?", (post_id,)
        ).fetchone()
        if existing:
            con.execute(
                """UPDATE post_metrics
                   SET views=?, likes=?, comments=?, shares=?, saves=?, clicks=?, recorded_at=?
                   WHERE post_id=?""",
                (views, likes, comments, shares, saves, clicks, now, post_id),
            )
            return existing["id"]
        else:
            cur = con.execute(
                """INSERT INTO post_metrics
                   (post_id, platform, topic, views, likes, comments, shares, saves, clicks, recorded_at)
                   VALUES (?,?,?,?,?,?,?,?,?,?)""",
                (post_id, post.platform, post.topic, views, likes, comments, shares, saves, clicks, now),
            )
            return cur.lastrowid


def get_all_metrics() -> list[dict]:
    with _conn() as con:
        rows = con.execute(
            """SELECT m.*, p.topic, p.platform
               FROM post_metrics m
               JOIN posts p ON p.id = m.post_id
               ORDER BY (m.likes + m.comments + m.shares + m.saves) DESC"""
        ).fetchall()
    result = []
    for r in rows:
        d = dict(r)
        d["recorded_at"] = datetime.fromisoformat(d["recorded_at"])
        result.append(d)
    return result


def get_metrics_by_platform() -> dict[str, dict]:
    with _conn() as con:
        rows = con.execute(
            """SELECT platform,
                      COUNT(*) as post_count,
                      SUM(views) as total_views,
                      SUM(likes) as total_likes,
                      SUM(comments) as total_comments,
                      SUM(shares) as total_shares,
                      SUM(saves) as total_saves,
                      SUM(clicks) as total_clicks
               FROM post_metrics
               GROUP BY platform"""
        ).fetchall()
    return {r["platform"]: dict(r) for r in rows}


# ── Planner reports ───────────────────────────────────────────────────────────

def insert_planner_report(report) -> int:
    from dataclasses import asdict
    with _conn() as con:
        cur = con.execute(
            """INSERT INTO planner_reports
               (feature_name, objective, complexity, phases, agent_tasks,
                files_to_create, files_to_modify, db_changes, security_notes,
                success_criteria, summary, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                report.feature_name,
                report.objective,
                report.complexity,
                json.dumps([asdict(p) for p in report.phases], ensure_ascii=False),
                json.dumps([asdict(t) for t in report.agent_tasks], ensure_ascii=False),
                json.dumps(report.files_to_create, ensure_ascii=False),
                json.dumps(report.files_to_modify, ensure_ascii=False),
                json.dumps(report.db_changes, ensure_ascii=False),
                json.dumps(report.security_notes, ensure_ascii=False),
                json.dumps(report.success_criteria, ensure_ascii=False),
                report.summary,
                report.created_at.isoformat(),
            ),
        )
    return cur.lastrowid


def list_planner_reports() -> list[dict]:
    with _conn() as con:
        rows = con.execute(
            "SELECT id, feature_name, complexity, created_at FROM planner_reports ORDER BY created_at DESC"
        ).fetchall()
    return [dict(r) for r in rows]


def get_planner_report(report_id: int) -> Optional[dict]:
    with _conn() as con:
        row = con.execute("SELECT * FROM planner_reports WHERE id = ?", (report_id,)).fetchone()
    if not row:
        return None
    d = dict(row)
    for field in ("phases", "agent_tasks", "files_to_create", "files_to_modify",
                  "db_changes", "security_notes", "success_criteria"):
        d[field] = json.loads(d[field])
    d["created_at"] = datetime.fromisoformat(d["created_at"])
    return d


# ── Brand config ──────────────────────────────────────────────────────────────

def save_brand(brand) -> None:
    """Upsert the single active brand config (always id=1)."""
    now = datetime.now().isoformat()
    with _conn() as con:
        existing = con.execute("SELECT id FROM brand_config LIMIT 1").fetchone()
        if existing:
            con.execute(
                """UPDATE brand_config SET brand_name=?, industry=?, tone=?,
                   target_audience=?, key_values=?, language=?, avoid=?, updated_at=?
                   WHERE id=?""",
                (
                    brand.brand_name, brand.industry, brand.tone,
                    brand.target_audience,
                    json.dumps(brand.key_values, ensure_ascii=False),
                    brand.language,
                    json.dumps(brand.avoid, ensure_ascii=False),
                    now, existing["id"],
                ),
            )
        else:
            con.execute(
                """INSERT INTO brand_config
                   (brand_name, industry, tone, target_audience, key_values, language, avoid, updated_at)
                   VALUES (?,?,?,?,?,?,?,?)""",
                (
                    brand.brand_name, brand.industry, brand.tone,
                    brand.target_audience,
                    json.dumps(brand.key_values, ensure_ascii=False),
                    brand.language,
                    json.dumps(brand.avoid, ensure_ascii=False),
                    now,
                ),
            )


def load_brand() -> Optional[dict]:
    """Return brand config as dict, or None if not configured yet."""
    with _conn() as con:
        row = con.execute("SELECT * FROM brand_config LIMIT 1").fetchone()
    if not row:
        return None
    d = dict(row)
    d["key_values"] = json.loads(d["key_values"])
    d["avoid"] = json.loads(d["avoid"])
    return d
