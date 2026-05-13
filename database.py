import sqlite3
import logging
from datetime import datetime
from typing import Optional, List, Dict, Any
from contextlib import contextmanager

logger = logging.getLogger(__name__)


class Database:
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._init_database()

    @contextmanager
    def _get_connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception as e:
            conn.rollback()
            logger.error(f"Database error: {e}")
            raise
        finally:
            conn.close()

    def _init_database(self) -> None:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS accounts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    account_name TEXT NOT NULL,
                    category TEXT NOT NULL,
                    feed_url TEXT UNIQUE NOT NULL,
                    enabled INTEGER DEFAULT 1,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS articles (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    link TEXT UNIQUE NOT NULL,
                    pub_time TIMESTAMP,
                    account_name TEXT NOT NULL,
                    category TEXT NOT NULL,
                    content TEXT,
                    fetched_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    score REAL DEFAULT 0.0,
                    summary TEXT,
                    selected INTEGER DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_articles_link ON articles(link)
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_articles_category ON articles(category)
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_articles_pub_time ON articles(pub_time)
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_articles_selected ON articles(selected)
            """)
            logger.info("Database initialized successfully")

    def insert_account(self, account_name: str, category: str, feed_url: str, enabled: bool = True) -> bool:
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT OR IGNORE INTO accounts (account_name, category, feed_url, enabled)
                    VALUES (?, ?, ?, ?)
                """, (account_name, category, feed_url, 1 if enabled else 0))
                return cursor.rowcount > 0
        except Exception as e:
            logger.error(f"Failed to insert account: {e}")
            return False

    def get_all_accounts(self) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM accounts WHERE enabled = 1")
            rows = cursor.fetchall()
            return [dict(row) for row in rows]

    def get_accounts_by_category(self, category: str) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM accounts WHERE category = ? AND enabled = 1", (category,))
            rows = cursor.fetchall()
            return [dict(row) for row in rows]

    def article_exists(self, link: str) -> bool:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT 1 FROM articles WHERE link = ?", (link,))
            return cursor.fetchone() is not None

    def insert_article(self, title: str, link: str, pub_time: Optional[str], account_name: str,
                       category: str, content: str) -> bool:
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                pub_time_parsed = None
                if pub_time:
                    try:
                        pub_time_parsed = datetime.strptime(pub_time[:25], '%a, %d %b %Y %H:%M:%S')
                    except ValueError:
                        try:
                            pub_time_parsed = datetime.strptime(pub_time[:10], '%Y-%m-%d')
                        except ValueError:
                            pub_time_parsed = datetime.now()
                cursor.execute("""
                    INSERT OR IGNORE INTO articles (title, link, pub_time, account_name, category, content)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (title, link, pub_time_parsed, account_name, category, content))
                return cursor.rowcount > 0
        except Exception as e:
            logger.error(f"Failed to insert article: {e}")
            return False

    def get_articles_by_date_range(self, start_date: datetime, end_date: datetime) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM articles
                WHERE pub_time >= ? AND pub_time <= ?
                ORDER BY category, score DESC
            """, (start_date, end_date))
            rows = cursor.fetchall()
            return [dict(row) for row in rows]

    def get_articles_by_category(self, category: str, start_date: Optional[datetime] = None,
                                  end_date: Optional[datetime] = None) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            if start_date and end_date:
                cursor.execute("""
                    SELECT * FROM articles
                    WHERE category = ? AND pub_time >= ? AND pub_time <= ?
                    ORDER BY score DESC
                """, (category, start_date, end_date))
            else:
                cursor.execute("""
                    SELECT * FROM articles
                    WHERE category = ?
                    ORDER BY score DESC
                """, (category,))
            rows = cursor.fetchall()
            return [dict(row) for row in rows]

    def update_article_score(self, article_id: int, score: float) -> bool:
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("UPDATE articles SET score = ? WHERE id = ?", (score, article_id))
                return cursor.rowcount > 0
        except Exception as e:
            logger.error(f"Failed to update article score: {e}")
            return False

    def update_article_summary(self, article_id: int, summary: str) -> bool:
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("UPDATE articles SET summary = ? WHERE id = ?", (summary, article_id))
                return cursor.rowcount > 0
        except Exception as e:
            logger.error(f"Failed to update article summary: {e}")
            return False

    def mark_article_selected(self, article_id: int, selected: bool = True) -> bool:
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("UPDATE articles SET selected = ? WHERE id = ?", (1 if selected else 0, article_id))
                return cursor.rowcount > 0
        except Exception as e:
            logger.error(f"Failed to mark article selected: {e}")
            return False

    def get_selected_articles(self, start_date: Optional[datetime] = None,
                              end_date: Optional[datetime] = None) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            if start_date and end_date:
                cursor.execute("""
                    SELECT * FROM articles
                    WHERE selected = 1 AND pub_time >= ? AND pub_time <= ?
                    ORDER BY category
                """, (start_date, end_date))
            else:
                cursor.execute("SELECT * FROM articles WHERE selected = 1 ORDER BY category")
            rows = cursor.fetchall()
            return [dict(row) for row in rows]

    def clear_selection(self) -> bool:
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("UPDATE articles SET selected = 0")
                return True
        except Exception as e:
            logger.error(f"Failed to clear selection: {e}")
            return False

    def get_article_by_id(self, article_id: int) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM articles WHERE id = ?", (article_id,))
            row = cursor.fetchone()
            return dict(row) if row else None

    def get_articles_without_summary(self, category: str, start_date: Optional[datetime] = None,
                                     end_date: Optional[datetime] = None) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            if start_date and end_date:
                cursor.execute("""
                    SELECT * FROM articles
                    WHERE category = ? AND pub_time >= ? AND pub_time <= ? AND (summary IS NULL OR summary = '')
                    ORDER BY score DESC
                """, (category, start_date, end_date))
            else:
                cursor.execute("""
                    SELECT * FROM articles
                    WHERE category = ? AND (summary IS NULL OR summary = '')
                    ORDER BY score DESC
                """, (category,))
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
