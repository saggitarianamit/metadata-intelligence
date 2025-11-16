"""DuckDB-based analytical store for job metadata.

Provides fast analytical queries for DataNet metadata (jobs, profiles, templates).
Completes the Hybrid RAG storage layer alongside Vector Store and Knowledge Graph.

Example:
    store = MetadataStore()
    store.load_from_json("data/mock_datanet")
    jobs = store.get_all_extract_jobs()
    profiles = store.search_profiles("REVENUE")
"""

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

import duckdb
from loguru import logger

from src.domain.datanet import ExtractJob, FileTemplate, LoadJob, Profile


class MetadataStore:
    """DuckDB-based analytical store for job metadata.

    This class provides a fast analytical database for querying DataNet metadata.
    It complements the Vector Store (semantic) and Knowledge Graph (structural)
    by enabling SQL-based analytical queries.

    Attributes:
        db_path: Path to DuckDB database file
        conn: DuckDB connection instance
    """

    def __init__(self, db_path: str = "./data/metadata.duckdb"):
        """Initialize metadata store.

        Args:
            db_path: Path to DuckDB database file (default: ./data/metadata.duckdb)
        """
        self.db_path = db_path
        self.conn = duckdb.connect(db_path)
        logger.info(f"Connected to DuckDB at {db_path}")
        self._create_schema()

    def _create_schema(self) -> None:
        """Create database schema for all tables."""
        logger.info("Creating database schema")

        # Extract jobs table
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS extract_jobs (
                job_id VARCHAR PRIMARY KEY,
                job_name VARCHAR,
                schedule VARCHAR,
                dependencies VARCHAR,
                last_run TIMESTAMP,
                owner VARCHAR
            )
        """)

        # Profiles table
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS profiles (
                profile_id VARCHAR PRIMARY KEY,
                name VARCHAR,
                extract_job_id VARCHAR,
                sql_file VARCHAR,
                output_tables VARCHAR,
                created_date TIMESTAMP,
                owner VARCHAR
            )
        """)

        # File templates table
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS file_templates (
                template_id VARCHAR PRIMARY KEY,
                name VARCHAR,
                source_profile_id VARCHAR,
                description VARCHAR
            )
        """)

        # Load jobs table
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS load_jobs (
                job_id VARCHAR PRIMARY KEY,
                job_name VARCHAR,
                file_template_id VARCHAR,
                target_table VARCHAR,
                schedule VARCHAR,
                dependencies VARCHAR,
                last_run TIMESTAMP,
                owner VARCHAR
            )
        """)

        logger.info("Schema created successfully")

    def clear_all(self) -> None:
        """Clear all data from all tables.

        Use with caution! This deletes all data from the metadata store.
        """
        logger.warning("Clearing all data from metadata store")
        self.conn.execute("DELETE FROM extract_jobs")
        self.conn.execute("DELETE FROM profiles")
        self.conn.execute("DELETE FROM file_templates")
        self.conn.execute("DELETE FROM load_jobs")
        logger.info("All data cleared")

    def load_from_json(self, json_dir: str = "data/mock_datanet") -> None:
        """Load all metadata from JSON files.

        Args:
            json_dir: Directory containing JSON metadata files
        """
        logger.info(f"Loading metadata from {json_dir}")
        json_path = Path(json_dir)

        # Load extract jobs
        jobs_file = json_path / "extract_jobs.json"
        if jobs_file.exists():
            with open(jobs_file) as f:
                jobs = json.load(f)
                for job in jobs:
                    self.conn.execute(
                        """
                        INSERT OR REPLACE INTO extract_jobs
                        (job_id, job_name, schedule, dependencies, owner)
                        VALUES (?, ?, ?, ?, ?)
                    """,
                        [
                            job["job_id"],
                            job["job_name"],
                            job.get("schedule"),
                            json.dumps(job.get("dependencies", [])),
                            job.get("owner"),
                        ],
                    )
                logger.info(f"Loaded {len(jobs)} extract jobs")

        # Load profiles
        profiles_file = json_path / "profiles.json"
        if profiles_file.exists():
            with open(profiles_file) as f:
                profiles = json.load(f)
                for profile in profiles:
                    self.conn.execute(
                        """
                        INSERT OR REPLACE INTO profiles
                        (profile_id, name, extract_job_id, sql_file, output_tables, owner)
                        VALUES (?, ?, ?, ?, ?, ?)
                    """,
                        [
                            profile["profile_id"],
                            profile["name"],
                            profile["extract_job_id"],
                            profile["sql_file"],
                            json.dumps(profile.get("output_tables", [])),
                            profile.get("owner"),
                        ],
                    )
                logger.info(f"Loaded {len(profiles)} profiles")

        # Load file templates
        templates_file = json_path / "file_templates.json"
        if templates_file.exists():
            with open(templates_file) as f:
                templates = json.load(f)
                for template in templates:
                    self.conn.execute(
                        """
                        INSERT OR REPLACE INTO file_templates
                        (template_id, name, source_profile_id, description)
                        VALUES (?, ?, ?, ?)
                    """,
                        [
                            template["template_id"],
                            template["name"],
                            template.get("source_profile_id"),
                            template.get("description"),
                        ],
                    )
                logger.info(f"Loaded {len(templates)} file templates")

        # Load load jobs
        load_jobs_file = json_path / "load_jobs.json"
        if load_jobs_file.exists():
            with open(load_jobs_file) as f:
                load_jobs = json.load(f)
                for job in load_jobs:
                    self.conn.execute(
                        """
                        INSERT OR REPLACE INTO load_jobs
                        (job_id, job_name, file_template_id, target_table, schedule, dependencies, owner)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                        [
                            job["job_id"],
                            job["job_name"],
                            job["file_template_id"],
                            job["target_table"],
                            job.get("schedule"),
                            json.dumps(job.get("dependencies", [])),
                            job.get("owner"),
                        ],
                    )
                logger.info(f"Loaded {len(load_jobs)} load jobs")

    def get_extract_job(self, job_id: str) -> Optional[ExtractJob]:
        """Get extract job by ID.

        Args:
            job_id: Job ID to retrieve

        Returns:
            ExtractJob object if found, None otherwise
        """
        result = self.conn.execute(
            """
            SELECT job_id, job_name, schedule, dependencies, owner
            FROM extract_jobs
            WHERE job_id = ?
        """,
            [job_id],
        ).fetchone()

        if not result:
            logger.warning(f"Extract job {job_id} not found")
            return None

        # Get profiles for this job
        profiles = self.get_profiles_by_job(job_id)

        return ExtractJob(
            job_id=result[0],
            job_name=result[1],
            schedule=result[2],
            dependencies=json.loads(result[3]) if result[3] else [],
            profiles=profiles,
        )

    def get_profiles_by_job(self, job_id: str) -> List[Profile]:
        """Get all profiles for a job.

        Args:
            job_id: Job ID to get profiles for

        Returns:
            List of Profile objects
        """
        results = self.conn.execute(
            """
            SELECT profile_id, name, extract_job_id, sql_file, output_tables, owner
            FROM profiles
            WHERE extract_job_id = ?
        """,
            [job_id],
        ).fetchall()

        profiles = []
        for row in results:
            profiles.append(
                Profile(
                    profile_id=row[0],
                    name=row[1],
                    sql_code="",  # Not stored in DB, load from file if needed
                    extract_job_id=row[2],
                    output_tables=json.loads(row[4]) if row[4] else [],
                )
            )

        return profiles

    def search_profiles(self, keyword: str) -> List[Profile]:
        """Search profiles by name.

        Args:
            keyword: Search keyword (case-insensitive partial match)

        Returns:
            List of matching Profile objects
        """
        logger.info(f"Searching profiles with keyword: {keyword}")

        results = self.conn.execute(
            """
            SELECT profile_id, name, extract_job_id, sql_file, output_tables, owner
            FROM profiles
            WHERE name LIKE ?
        """,
            [f"%{keyword}%"],
        ).fetchall()

        profiles = []
        for row in results:
            profiles.append(
                Profile(
                    profile_id=row[0],
                    name=row[1],
                    sql_code="",
                    extract_job_id=row[2],
                    output_tables=json.loads(row[4]) if row[4] else [],
                )
            )

        logger.info(f"Found {len(profiles)} profiles matching '{keyword}'")
        return profiles

    def get_job_dependencies(self, job_id: str) -> List[str]:
        """Get dependency chain for a job.

        Args:
            job_id: Job ID to get dependencies for

        Returns:
            List of job IDs that this job depends on
        """
        result = self.conn.execute(
            """
            SELECT dependencies
            FROM extract_jobs
            WHERE job_id = ?
        """,
            [job_id],
        ).fetchone()

        if not result or not result[0]:
            return []

        return json.loads(result[0])

    def get_all_extract_jobs(self) -> List[ExtractJob]:
        """Get all extract jobs.

        Returns:
            List of all ExtractJob objects
        """
        logger.info("Retrieving all extract jobs")

        results = self.conn.execute(
            """
            SELECT job_id, job_name, schedule, dependencies, owner
            FROM extract_jobs
        """
        ).fetchall()

        jobs = []
        for row in results:
            profiles = self.get_profiles_by_job(row[0])
            jobs.append(
                ExtractJob(
                    job_id=row[0],
                    job_name=row[1],
                    schedule=row[2],
                    dependencies=json.loads(row[3]) if row[3] else [],
                    profiles=profiles,
                )
            )

        logger.info(f"Retrieved {len(jobs)} extract jobs")
        return jobs

    def get_all_load_jobs(self) -> List[LoadJob]:
        """Get all load jobs.

        Returns:
            List of all LoadJob objects
        """
        logger.info("Retrieving all load jobs")

        results = self.conn.execute(
            """
            SELECT job_id, job_name, file_template_id, target_table, schedule, dependencies, owner
            FROM load_jobs
        """
        ).fetchall()

        jobs = []
        for row in results:
            jobs.append(
                LoadJob(
                    job_id=row[0],
                    job_name=row[1],
                    file_template_id=row[2],
                    target_table=row[3],
                    schedule=row[4],
                    dependencies=json.loads(row[5]) if row[5] else [],
                )
            )

        logger.info(f"Retrieved {len(jobs)} load jobs")
        return jobs

    def query(self, sql: str) -> List[Dict[str, Any]]:
        """Execute arbitrary SQL query.

        Args:
            sql: SQL query to execute

        Returns:
            List of dictionaries with query results
        """
        logger.debug(f"Executing query: {sql}")
        results = self.conn.execute(sql).fetchall()
        columns = [desc[0] for desc in self.conn.description]

        return [dict(zip(columns, row)) for row in results]

    def get_stats(self) -> Dict[str, int]:
        """Get database statistics.

        Returns:
            Dictionary with counts for each table
        """
        stats = {}

        stats["extract_jobs"] = self.conn.execute(
            "SELECT COUNT(*) FROM extract_jobs"
        ).fetchone()[0]
        stats["profiles"] = self.conn.execute(
            "SELECT COUNT(*) FROM profiles"
        ).fetchone()[0]
        stats["file_templates"] = self.conn.execute(
            "SELECT COUNT(*) FROM file_templates"
        ).fetchone()[0]
        stats["load_jobs"] = self.conn.execute(
            "SELECT COUNT(*) FROM load_jobs"
        ).fetchone()[0]

        return stats

    def close(self) -> None:
        """Close database connection."""
        self.conn.close()
        logger.info("Database connection closed")
