import os
import json
import time
import hashlib
import sqlite3

from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
from collections import deque

from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parents[1]

load_dotenv(BASE_DIR / ".env")

CACHE_PATH = (
    BASE_DIR / "data" / "processed" / "ai_cache.db"
)

MAX_RPM = int(os.getenv("AI_MAX_RPM", "10"))
MAX_RPD = int(os.getenv("AI_MAX_RPD", "400"))

QUOTA_TIMEZONE = ZoneInfo("America/Los_Angeles")


class AIController:

    def __init__(self):

        CACHE_PATH.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self.connection = sqlite3.connect(
            CACHE_PATH
        )

        self.recent_requests = deque()

        self.initialize_database()


    def initialize_database(self):

        self.connection.executescript("""
            CREATE TABLE IF NOT EXISTS ai_cache (
                cache_key TEXT PRIMARY KEY,
                response TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS ai_usage (
                usage_date TEXT PRIMARY KEY,
                request_count INTEGER NOT NULL
            );
        """)

        self.connection.commit()


    def current_date(self):

        return datetime.now(
            QUOTA_TIMEZONE
        ).date().isoformat()


    def create_cache_key(self, payload):

        content = json.dumps(
            payload,
            ensure_ascii=False,
            sort_keys=True
        )

        return hashlib.sha256(
            content.encode("utf-8")
        ).hexdigest()


    def get_cached_response(self, cache_key):

        result = self.connection.execute(
            """
            SELECT response
            FROM ai_cache
            WHERE cache_key = ?
            """,
            (cache_key,)
        ).fetchone()

        if result is None:
            return None

        return json.loads(result[0])


    def save_response(self, cache_key, response):

        self.connection.execute(
            """
            INSERT OR REPLACE INTO ai_cache
            VALUES (?, ?, ?)
            """,
            (
                cache_key,
                json.dumps(
                    response,
                    ensure_ascii=False
                ),
                datetime.now().isoformat()
            )
        )

        self.connection.commit()


    def daily_usage(self):

        result = self.connection.execute(
            """
            SELECT request_count
            FROM ai_usage
            WHERE usage_date = ?
            """,
            (self.current_date(),)
        ).fetchone()

        return result[0] if result else 0


    def wait_for_rate_limit(self):

        while True:

            now = time.monotonic()

            while (
                self.recent_requests
                and now - self.recent_requests[0] >= 60
            ):

                self.recent_requests.popleft()

            if len(self.recent_requests) < MAX_RPM:
                return

            wait_time = (
                60 - (now - self.recent_requests[0])
            )

            time.sleep(max(wait_time, 0.1))


    def reserve_request(self):

        self.wait_for_rate_limit()

        self.connection.execute("BEGIN IMMEDIATE")

        try:

            if self.daily_usage() >= MAX_RPD:

                raise RuntimeError(
                    "Daily AI request limit reached"
                )

            self.connection.execute(
                """
                INSERT INTO ai_usage (
                    usage_date,
                    request_count
                )
                VALUES (?, 1)

                ON CONFLICT(usage_date)
                DO UPDATE SET
                    request_count = request_count + 1
                """,
                (self.current_date(),)
            )

            self.connection.commit()

        except Exception:

            self.connection.rollback()
            raise

        self.recent_requests.append(
            time.monotonic()
        )


    def close(self):

        self.connection.close()