"""Core domain entities for metadata intelligence system.

These models represent the fundamental concepts in data lineage and metadata:
- Tables and Columns (data structures)
- Transforms (operations that create relationships)
- Business Rules (semantic meaning)
- Knowledge Nodes (auto-generated documentation)
- Lineage (relationships between entities)
"""

from datetime import datetime
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


class DataType(str, Enum):
    """SQL data types."""

    STRING = "STRING"
    INTEGER = "INTEGER"
    FLOAT = "FLOAT"
    BOOLEAN = "BOOLEAN"
    DATE = "DATE"
    TIMESTAMP = "TIMESTAMP"
    DECIMAL = "DECIMAL"
    ARRAY = "ARRAY"
    STRUCT = "STRUCT"
    UNKNOWN = "UNKNOWN"


class TransformType(str, Enum):
    """Types of transformations that can occur in SQL."""

    SELECT = "SELECT"
    JOIN = "JOIN"
    AGGREGATE = "AGGREGATE"
    FILTER = "FILTER"
    UNION = "UNION"
    WINDOW = "WINDOW"
    CASE = "CASE"
    CAST = "CAST"
    CUSTOM = "CUSTOM"


class Column(BaseModel):
    """Represents a database column with metadata.

    Attributes:
        name: Column name
        table_name: Parent table name
        data_type: SQL data type
        description: Human-readable description
        is_nullable: Whether column accepts NULL values
        is_primary_key: Whether this is a primary key
        is_foreign_key: Whether this is a foreign key
        source_columns: List of upstream columns this is derived from
    """

    name: str
    table_name: str
    data_type: DataType = DataType.UNKNOWN
    description: Optional[str] = None
    is_nullable: bool = True
    is_primary_key: bool = False
    is_foreign_key: bool = False
    source_columns: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)

    @property
    def fully_qualified_name(self) -> str:
        """Returns table.column format."""
        return f"{self.table_name}.{self.name}"


class Table(BaseModel):
    """Represents a database table with metadata.

    Attributes:
        name: Table name
        schema: Database schema name
        database: Database name
        columns: List of columns in this table
        description: Human-readable description
        source_tables: List of upstream tables this is derived from
        row_count: Estimated row count (if known)
        created_at: When this table was created
        updated_at: When this table was last updated
    """

    name: str
    schema: Optional[str] = None
    database: Optional[str] = None
    columns: list[Column] = Field(default_factory=list)
    description: Optional[str] = None
    source_tables: list[str] = Field(default_factory=list)
    row_count: Optional[int] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    metadata: dict[str, Any] = Field(default_factory=dict)

    @property
    def fully_qualified_name(self) -> str:
        """Returns database.schema.table format."""
        parts = [p for p in [self.database, self.schema, self.name] if p]
        return ".".join(parts)

    def add_column(self, column: Column) -> None:
        """Add a column to this table."""
        column.table_name = self.name
        self.columns.append(column)

    def get_column(self, name: str) -> Optional[Column]:
        """Get a column by name."""
        for col in self.columns:
            if col.name == name:
                return col
        return None


class Transform(BaseModel):
    """Represents a data transformation operation.

    This captures the logic of how data flows from source to target,
    including the type of operation and the SQL logic used.

    Attributes:
        transform_type: Type of transformation (SELECT, JOIN, etc.)
        source_columns: Input columns
        target_column: Output column
        logic: SQL expression or business logic
        description: Human-readable explanation
    """

    transform_type: TransformType
    source_columns: list[str] = Field(default_factory=list)
    target_column: Optional[str] = None
    logic: Optional[str] = None
    description: Optional[str] = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class BusinessRule(BaseModel):
    """Represents a business rule or semantic meaning.

    Business rules capture the "why" behind transformations:
    - Aggregation rules (e.g., "sum of daily transactions")
    - Filtering logic (e.g., "only active customers")
    - Business definitions (e.g., "revenue = price * quantity")

    Attributes:
        name: Name of the business rule
        description: Full explanation
        applies_to: Tables/columns this rule applies to
        rule_text: The actual business logic
        examples: Example data demonstrating the rule
        confidence: AI confidence score (0-1) for auto-generated rules
    """

    name: str
    description: str
    applies_to: list[str] = Field(default_factory=list)
    rule_text: Optional[str] = None
    examples: list[dict[str, Any]] = Field(default_factory=list)
    confidence: Optional[float] = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class KnowledgeNode(BaseModel):
    """Represents an auto-generated knowledge/documentation node.

    This is the output we want to generate - similar to your BA's manual docs.
    Contains context, instructions, examples, and business rules.

    Attributes:
        node_id: Unique identifier
        title: Node title (e.g., "core_cycle_aggregation")
        context: Background information
        instructions: Step-by-step guide
        examples: Code examples and sample data
        business_rules: Related business rules
        related_tables: Tables referenced in this node
        related_columns: Columns referenced in this node
        generated_by_ai: Whether this was auto-generated
        reviewed_by_human: Whether a human has reviewed it
        created_at: Creation timestamp
        updated_at: Last update timestamp
    """

    node_id: str
    title: str
    context: Optional[str] = None
    instructions: Optional[str] = None
    examples: list[dict[str, Any]] = Field(default_factory=list)
    business_rules: list[BusinessRule] = Field(default_factory=list)
    related_tables: list[str] = Field(default_factory=list)
    related_columns: list[str] = Field(default_factory=list)
    generated_by_ai: bool = False
    reviewed_by_human: bool = False
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
    metadata: dict[str, Any] = Field(default_factory=dict)


class Lineage(BaseModel):
    """Represents a lineage relationship between data entities.

    Captures how data flows from source to target through transformations.

    Attributes:
        source: Source entity (table.column or table)
        target: Target entity (table.column or table)
        transform: The transformation that creates this relationship
        confidence: AI confidence in this lineage (0-1)
    """

    source: str
    target: str
    transform: Optional[Transform] = None
    confidence: float = 1.0
    metadata: dict[str, Any] = Field(default_factory=dict)
