"""DataNet-specific domain models for metadata intelligence system.

These models represent entities from DataNet ETL tool:
- Extract Jobs with SQL Profiles
- Load Jobs with File Templates
- SQL Clusters (pattern detection)
- Concept Nodes (auto-generated BA documentation)
"""

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class Profile(BaseModel):
    """SQL profile in DataNet extract job.

    A profile contains SQL code that extracts data from source systems.
    It's the atomic unit of ETL logic in DataNet.

    Attributes:
        profile_id: Unique identifier for the profile
        name: Human-readable name
        sql_code: The actual SQL code (can be 1000+ lines)
        extract_job_id: Parent extract job ID
        output_tables: Tables/file templates this profile writes to
        created_date: When this profile was created
        owner: Who owns/maintains this profile
        schedule: Cron expression or frequency description
        dependencies: Other profile IDs this depends on
        metadata: Additional metadata (tags, descriptions, etc.)
    """

    profile_id: str
    name: str
    sql_code: str
    extract_job_id: str
    output_tables: List[str] = Field(default_factory=list)
    created_date: Optional[datetime] = None
    owner: Optional[str] = None
    schedule: Optional[str] = None
    dependencies: List[str] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)

    @property
    def sql_line_count(self) -> int:
        """Count lines of SQL code."""
        return len(self.sql_code.split("\n"))


class ExtractJob(BaseModel):
    """DataNet extract job containing SQL profiles.

    An extract job is a collection of related SQL profiles
    that run together on a schedule.

    Attributes:
        job_id: Unique identifier
        job_name: Human-readable name
        profiles: List of SQL profiles in this job
        schedule: Cron expression or frequency
        dependencies: Other job IDs this depends on
        last_run: Last successful run timestamp
        description: What this job does
        owner: Who owns/maintains this job
        tags: Categorization tags
    """

    job_id: str
    job_name: str
    profiles: List[Profile] = Field(default_factory=list)
    schedule: Optional[str] = None
    dependencies: List[str] = Field(default_factory=list)
    last_run: Optional[datetime] = None
    description: Optional[str] = None
    owner: Optional[str] = None
    tags: List[str] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)

    @property
    def total_profiles(self) -> int:
        """Count of profiles in this job."""
        return len(self.profiles)

    @property
    def total_sql_lines(self) -> int:
        """Total lines of SQL across all profiles."""
        return sum(p.sql_line_count for p in self.profiles)


class FileTemplate(BaseModel):
    """File template used by load jobs.

    File templates define the structure of flat files
    that load jobs consume.

    Attributes:
        template_id: Unique identifier
        name: Template name
        column_names: List of column names in file
        column_types: List of data types (aligned with column_names)
        delimiter: Field delimiter (e.g., '|', ',', '\t')
        source_profile_id: Which profile generates this file (if any)
        target_table: Which table this loads into
        description: What data this template contains
    """

    template_id: str
    name: str
    column_names: List[str] = Field(default_factory=list)
    column_types: List[str] = Field(default_factory=list)
    delimiter: str = "|"
    source_profile_id: Optional[str] = None
    target_table: Optional[str] = None
    description: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)

    @property
    def column_count(self) -> int:
        """Number of columns in template."""
        return len(self.column_names)


class LoadJob(BaseModel):
    """DataNet load job consuming file templates.

    Load jobs read flat files and load them into database tables.

    Attributes:
        job_id: Unique identifier
        job_name: Human-readable name
        file_template_id: Which file template this job consumes
        target_table: Destination table name
        schedule: Cron expression or frequency
        dependencies: Other job IDs this depends on
        last_run: Last successful run timestamp
        description: What this job does
        owner: Who owns/maintains this job
    """

    job_id: str
    job_name: str
    file_template_id: str
    target_table: str
    schedule: Optional[str] = None
    dependencies: List[str] = Field(default_factory=list)
    last_run: Optional[datetime] = None
    description: Optional[str] = None
    owner: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)


class SQLCluster(BaseModel):
    """Group of related SQLs implementing similar logic.

    This is the output of pattern detection. Multiple SQL profiles
    that do similar things (e.g., all calculate core cycle aggregation)
    are grouped into a cluster.

    Attributes:
        cluster_id: Unique identifier
        cluster_name: Human-readable name (e.g., "core_cycle_aggregation")
        profile_ids: List of profile IDs in this cluster
        shared_pattern: Description of what makes them similar
        common_tables: Tables used by all profiles in cluster
        common_logic: Natural language description of shared logic
        variations: How profiles differ from each other
        similarity_score: Average similarity (0-1)
        representative_profile_id: The "best" example profile
        detected_at: When this cluster was detected
    """

    cluster_id: str
    cluster_name: str
    profile_ids: List[str] = Field(default_factory=list)
    shared_pattern: str
    common_tables: List[str] = Field(default_factory=list)
    common_logic: str
    variations: Dict[str, Any] = Field(default_factory=dict)
    similarity_score: float = Field(ge=0.0, le=1.0)
    representative_profile_id: Optional[str] = None
    detected_at: datetime = Field(default_factory=datetime.now)
    metadata: Dict[str, Any] = Field(default_factory=dict)

    @property
    def cluster_size(self) -> int:
        """Number of profiles in cluster."""
        return len(self.profile_ids)


class ConceptNode(BaseModel):
    """Auto-generated BA-quality documentation node.

    This is the final output - a knowledge node like the
    core_cycle_aggregation example you showed me. It combines
    context, instructions, examples, and business rules.

    Attributes:
        concept_id: Unique identifier
        concept_name: Human-readable name
        context: Business context (what/why this concept exists)
        instructions: Step-by-step how-to guide
        examples: Concrete code/data examples
        rules: Business rules that must be followed
        output_format: Expected structure of output
        metric_relationships: How metrics relate to each other
        source_profile_ids: Which profiles this was generated from
        source_cluster_id: Which cluster this came from
        confidence_score: AI confidence in this node (0-1)
        gaps: What information is missing / needs BA input
        related_concepts: Other concept node IDs related to this
        generated_at: When this was generated
        reviewed_by: Who reviewed/approved this
        approved: Whether a human has approved this
    """

    concept_id: str
    concept_name: str
    context: str
    instructions: str
    examples: List[Dict[str, Any]] = Field(default_factory=list)
    rules: List[str] = Field(default_factory=list)
    output_format: str
    metric_relationships: Dict[str, str] = Field(default_factory=dict)
    source_profile_ids: List[str] = Field(default_factory=list)
    source_cluster_id: Optional[str] = None
    confidence_score: float = Field(ge=0.0, le=1.0)
    gaps: List[str] = Field(default_factory=list)
    related_concepts: List[str] = Field(default_factory=list)
    generated_at: datetime = Field(default_factory=datetime.now)
    reviewed_by: Optional[str] = None
    approved: bool = False
    metadata: Dict[str, Any] = Field(default_factory=dict)

    def to_xml(self) -> str:
        """Export as XML (like BA's manual documentation).

        Returns:
            XML string representation of this concept node
        """
        xml_parts = [
            f'<concept id="{self.concept_id}" name="{self.concept_name}">',
            "  <context>",
            f"    {self.context}",
            "  </context>",
            "  <instructions>",
            f"    {self.instructions}",
            "  </instructions>",
            "  <rules>",
        ]

        for rule in self.rules:
            xml_parts.append(f"    <rule>{rule}</rule>")

        xml_parts.append("  </rules>")
        xml_parts.append("  <output_format>")
        xml_parts.append(f"    {self.output_format}")
        xml_parts.append("  </output_format>")

        if self.gaps:
            xml_parts.append("  <gaps>")
            for gap in self.gaps:
                xml_parts.append(f"    <gap>{gap}</gap>")
            xml_parts.append("  </gaps>")

        xml_parts.append(f"  <metadata confidence=\"{self.confidence_score}\" approved=\"{self.approved}\"/>")
        xml_parts.append("</concept>")

        return "\n".join(xml_parts)

    @property
    def completeness_score(self) -> float:
        """Calculate how complete this node is (1.0 = fully complete).

        A complete node has context, instructions, examples, rules,
        output format, and no gaps.
        """
        score = 0.0
        score += 0.2 if self.context else 0.0
        score += 0.2 if self.instructions else 0.0
        score += 0.2 if self.examples else 0.0
        score += 0.2 if self.rules else 0.0
        score += 0.2 if self.output_format else 0.0
        score -= 0.1 * len(self.gaps)  # Penalty for gaps

        return max(0.0, min(1.0, score))
