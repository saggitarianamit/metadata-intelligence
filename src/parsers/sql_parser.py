"""SQL Parser using sqlglot for extracting metadata and lineage.

This parser uses sqlglot to:
1. Parse SQL queries into Abstract Syntax Trees (AST)
2. Extract table and column references
3. Identify transformations (JOINs, aggregations, filters)
4. Build lineage relationships
"""

from typing import Any

import sqlglot
from sqlglot import exp
from loguru import logger

from src.domain.entities import (
    Column,
    DataType,
    Lineage,
    Table,
    Transform,
    TransformType,
)


class SQLParser:
    """Parse SQL queries and extract metadata.

    Uses sqlglot for robust SQL parsing across multiple dialects.
    Supports: PostgreSQL, MySQL, Snowflake, BigQuery, Redshift, and more.

    Example:
        parser = SQLParser(dialect="postgres")
        tables = parser.extract_tables(sql_query)
        lineage = parser.extract_lineage(sql_query)
    """

    def __init__(self, dialect: str = "postgres"):
        """Initialize parser with SQL dialect.

        Args:
            dialect: SQL dialect (postgres, mysql, snowflake, bigquery, etc.)
        """
        self.dialect = dialect
        logger.info(f"SQLParser initialized with dialect: {dialect}")

    def parse(self, sql: str) -> exp.Expression | None:
        """Parse SQL string into AST.

        Args:
            sql: SQL query string

        Returns:
            Parsed expression tree or None if parsing fails
        """
        try:
            parsed = sqlglot.parse_one(sql, dialect=self.dialect)
            logger.debug(f"Successfully parsed SQL: {sql[:100]}...")
            return parsed
        except Exception as e:
            logger.error(f"Failed to parse SQL: {e}")
            return None

    def extract_tables(self, sql: str) -> list[Table]:
        """Extract all table references from SQL query.

        Args:
            sql: SQL query string

        Returns:
            List of Table objects found in the query
        """
        parsed = self.parse(sql)
        if not parsed:
            return []

        tables: dict[str, Table] = {}

        # Find all table references in FROM and JOIN clauses
        for table_node in parsed.find_all(exp.Table):
            table_name = table_node.name
            schema = table_node.db if hasattr(table_node, "db") else None
            database = table_node.catalog if hasattr(table_node, "catalog") else None

            # Create unique key for table
            key = f"{database}.{schema}.{table_name}" if database and schema else table_name

            if key not in tables:
                tables[key] = Table(
                    name=table_name,
                    schema=schema,
                    database=database,
                )
                logger.debug(f"Found table: {key}")

        return list(tables.values())

    def extract_columns(self, sql: str, table_name: str | None = None) -> list[Column]:
        """Extract column references from SQL query.

        Args:
            sql: SQL query string
            table_name: Optional table name to scope columns to

        Returns:
            List of Column objects found in the query
        """
        parsed = self.parse(sql)
        if not parsed:
            return []

        columns: dict[str, Column] = {}

        # Find all column references
        for col_node in parsed.find_all(exp.Column):
            col_name = col_node.name
            col_table = col_node.table if hasattr(col_node, "table") else table_name or "unknown"

            # Create unique key
            key = f"{col_table}.{col_name}"

            if key not in columns:
                columns[key] = Column(
                    name=col_name,
                    table_name=col_table,
                )
                logger.debug(f"Found column: {key}")

        return list(columns.values())

    def extract_select_columns(self, sql: str) -> list[dict[str, Any]]:
        """Extract SELECT columns with their expressions and aliases.

        Args:
            sql: SQL query string

        Returns:
            List of dicts with column metadata (name, expression, alias)
        """
        parsed = self.parse(sql)
        if not parsed:
            return []

        select_cols = []

        # Find SELECT statement
        select_stmt = parsed.find(exp.Select)
        if not select_stmt:
            return []

        # Extract each selected column
        for expression in select_stmt.expressions:
            col_info: dict[str, Any] = {
                "expression": expression.sql(dialect=self.dialect),
                "alias": None,
                "name": None,
            }

            # Check if it has an alias
            if isinstance(expression, exp.Alias):
                col_info["alias"] = expression.alias
                col_info["name"] = expression.alias
                col_info["expression"] = expression.this.sql(dialect=self.dialect)
            elif isinstance(expression, exp.Column):
                col_info["name"] = expression.name
            else:
                # For complex expressions without alias
                col_info["name"] = "expr"

            select_cols.append(col_info)
            logger.debug(f"Found SELECT column: {col_info}")

        return select_cols

    def extract_joins(self, sql: str) -> list[dict[str, Any]]:
        """Extract JOIN operations from SQL query.

        Args:
            sql: SQL query string

        Returns:
            List of dicts with join metadata (type, left_table, right_table, condition)
        """
        parsed = self.parse(sql)
        if not parsed:
            return []

        joins = []

        # Find all JOIN nodes
        for join_node in parsed.find_all(exp.Join):
            join_info = {
                "type": join_node.side if hasattr(join_node, "side") else "INNER",
                "right_table": join_node.this.name if isinstance(join_node.this, exp.Table) else "unknown",
                "condition": join_node.args.get("on").sql(dialect=self.dialect) if "on" in join_node.args else None,
            }
            joins.append(join_info)
            logger.debug(f"Found JOIN: {join_info}")

        return joins

    def extract_where_filters(self, sql: str) -> list[str]:
        """Extract WHERE clause filters.

        Args:
            sql: SQL query string

        Returns:
            List of filter conditions as strings
        """
        parsed = self.parse(sql)
        if not parsed:
            return []

        filters = []

        # Find WHERE clause
        where_node = parsed.find(exp.Where)
        if where_node:
            # Convert entire WHERE condition to SQL string
            filter_sql = where_node.this.sql(dialect=self.dialect)
            filters.append(filter_sql)
            logger.debug(f"Found WHERE filter: {filter_sql}")

        return filters

    def extract_aggregations(self, sql: str) -> list[dict[str, Any]]:
        """Extract aggregation functions (SUM, COUNT, AVG, etc.).

        Args:
            sql: SQL query string

        Returns:
            List of dicts with aggregation metadata
        """
        parsed = self.parse(sql)
        if not parsed:
            return []

        aggregations = []

        # Common aggregation function types
        agg_functions = [
            exp.Sum,
            exp.Count,
            exp.Avg,
            exp.Min,
            exp.Max,
            exp.GroupConcat,
        ]

        for agg_type in agg_functions:
            for agg_node in parsed.find_all(agg_type):
                agg_info = {
                    "function": agg_node.sql_name(),
                    "expression": agg_node.sql(dialect=self.dialect),
                    "args": [arg.sql(dialect=self.dialect) for arg in agg_node.args.values() if arg],
                }
                aggregations.append(agg_info)
                logger.debug(f"Found aggregation: {agg_info}")

        return aggregations

    def extract_lineage(self, sql: str, target_table: str | None = None) -> list[Lineage]:
        """Extract column-level lineage from SQL query.

        This is a simplified lineage extraction. For complex queries,
        we'll enhance this with AI-based semantic analysis.

        Args:
            sql: SQL query string
            target_table: Name of the target table being created/populated

        Returns:
            List of Lineage objects showing data flow
        """
        parsed = self.parse(sql)
        if not parsed:
            return []

        lineages = []

        # Get source tables
        source_tables = self.extract_tables(sql)

        # Get target columns from SELECT
        select_cols = self.extract_select_columns(sql)

        # Create lineage for each selected column
        for col in select_cols:
            target_col = f"{target_table}.{col['name']}" if target_table else col["name"]

            # Simple heuristic: if expression contains a column reference,
            # that's a source column
            source_columns = self.extract_columns(col["expression"])

            for source_col in source_columns:
                lineage = Lineage(
                    source=source_col.fully_qualified_name,
                    target=target_col,
                    confidence=0.8,  # Medium confidence for basic parsing
                )
                lineages.append(lineage)
                logger.debug(f"Created lineage: {source_col.fully_qualified_name} -> {target_col}")

        return lineages

    def analyze_query(self, sql: str) -> dict[str, Any]:
        """Perform complete analysis of SQL query.

        Args:
            sql: SQL query string

        Returns:
            Dictionary with all extracted metadata
        """
        return {
            "tables": self.extract_tables(sql),
            "columns": self.extract_columns(sql),
            "select_columns": self.extract_select_columns(sql),
            "joins": self.extract_joins(sql),
            "filters": self.extract_where_filters(sql),
            "aggregations": self.extract_aggregations(sql),
        }
