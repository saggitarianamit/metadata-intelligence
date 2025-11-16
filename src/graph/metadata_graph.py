"""Knowledge graph for metadata lineage and relationships.

Uses NetworkX to build a graph of:
- Profiles (SQL queries)
- Extract Jobs (collections of profiles)
- Tables (data sources/targets)
- Columns (granular lineage)

Enables queries like:
- "Which profiles use table X?"
- "What are the upstream sources for profile Y?"
- "What breaks if I change table Z?"

Example:
    graph = MetadataGraph()
    graph.add_profile(profile, parse_sql=True)
    profiles = graph.find_profiles_using_table("fact.deliveries")
"""

from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

import matplotlib.pyplot as plt
import networkx as nx
from loguru import logger

from src.domain.datanet import ExtractJob, Profile
from src.parsers.sql_parser import SQLParser


class MetadataGraph:
    """Knowledge graph for storing and querying metadata relationships.

    This graph tracks relationships between:
    - Profiles → Tables (uses_table, produces_table)
    - Jobs → Profiles (contains)
    - Profiles → Profiles (depends_on)
    - Tables → Columns (has_column)

    Attributes:
        graph: NetworkX DiGraph storing all relationships
        sql_parser: SQLParser instance for extracting metadata from SQL
    """

    def __init__(self, dialect: str = "postgres"):
        """Initialize metadata graph.

        Args:
            dialect: SQL dialect for parser (postgres, snowflake, etc.)
        """
        logger.info(f"Initializing MetadataGraph with dialect: {dialect}")
        self.graph = nx.DiGraph()
        self.sql_parser = SQLParser(dialect=dialect)
        logger.info("MetadataGraph initialized")

    def add_profile(
        self, profile: Profile, parse_sql: bool = True
    ) -> None:
        """Add SQL profile to graph and extract relationships.

        Args:
            profile: Profile object containing SQL code
            parse_sql: Whether to parse SQL and extract tables (default True)
        """
        logger.info(f"Adding profile {profile.profile_id} to graph")

        # Add profile node
        self.graph.add_node(
            profile.profile_id,
            node_type="profile",
            name=profile.name,
            extract_job_id=profile.extract_job_id,
            sql_line_count=profile.sql_line_count,
        )

        # Parse SQL and extract tables if requested
        if parse_sql and profile.sql_code:
            try:
                tables = self.sql_parser.extract_tables(profile.sql_code)

                for table in tables:
                    table_fqn = table.fully_qualified_name

                    # Add table node if not exists
                    if table_fqn not in self.graph:
                        self.graph.add_node(
                            table_fqn,
                            node_type="table",
                            table_name=table.name,
                            schema=table.schema,
                            database=table.database,
                        )

                    # Add edge: profile uses table
                    self.graph.add_edge(
                        profile.profile_id,
                        table_fqn,
                        edge_type="uses_table",
                    )

                    logger.debug(f"  Profile {profile.profile_id} uses table {table_fqn}")

            except Exception as e:
                logger.warning(f"Failed to parse SQL for {profile.profile_id}: {e}")

        # Add produces_table edges based on output_tables
        for output_table in profile.output_tables:
            # Add table node if not exists
            if output_table not in self.graph:
                self.graph.add_node(
                    output_table,
                    node_type="table",
                    table_name=output_table.split(".")[-1],
                )

            # Add edge: profile produces table
            self.graph.add_edge(
                profile.profile_id,
                output_table,
                edge_type="produces_table",
            )

            logger.debug(f"  Profile {profile.profile_id} produces table {output_table}")

        logger.info(f"Added profile {profile.profile_id} with relationships")

    def add_extract_job(self, extract_job: ExtractJob) -> None:
        """Add extract job and its profiles to graph.

        Args:
            extract_job: ExtractJob containing multiple profiles
        """
        logger.info(f"Adding extract job {extract_job.job_id} to graph")

        # Add job node
        self.graph.add_node(
            extract_job.job_id,
            node_type="extract_job",
            job_name=extract_job.job_name,
            profile_count=len(extract_job.profiles),
            schedule=extract_job.schedule,
        )

        # Add profiles and relationships
        for profile in extract_job.profiles:
            self.add_profile(profile, parse_sql=True)

            # Add edge: job contains profile
            self.graph.add_edge(
                extract_job.job_id,
                profile.profile_id,
                edge_type="contains",
            )

        # Add job dependencies
        for dep_job_id in extract_job.dependencies:
            if dep_job_id not in self.graph:
                self.graph.add_node(
                    dep_job_id,
                    node_type="extract_job",
                )

            self.graph.add_edge(
                extract_job.job_id,
                dep_job_id,
                edge_type="depends_on",
            )

        logger.info(f"Added extract job {extract_job.job_id} with {len(extract_job.profiles)} profiles")

    def find_profiles_using_table(self, table_name: str) -> List[str]:
        """Find all profiles that use a specific table.

        Args:
            table_name: Table name to search for (can be partial or full)

        Returns:
            List of profile IDs that use this table
        """
        logger.info(f"Finding profiles using table: {table_name}")

        profiles = []

        # Find table nodes matching the name
        matching_tables = [
            node
            for node, data in self.graph.nodes(data=True)
            if data.get("node_type") == "table"
            and (
                table_name in node
                or table_name == data.get("table_name")
            )
        ]

        logger.debug(f"Found {len(matching_tables)} matching tables: {matching_tables}")

        # Find profiles that use these tables
        for table_node in matching_tables:
            # Get predecessors (nodes with edges pointing to this table)
            predecessors = list(self.graph.predecessors(table_node))

            for pred in predecessors:
                node_data = self.graph.nodes[pred]
                if node_data.get("node_type") == "profile":
                    # Check if edge is uses_table
                    edge_data = self.graph.get_edge_data(pred, table_node)
                    if edge_data and edge_data.get("edge_type") == "uses_table":
                        if pred not in profiles:
                            profiles.append(pred)

        logger.info(f"Found {len(profiles)} profiles using table {table_name}")
        return profiles

    def get_upstream_tables(self, profile_id: str) -> List[str]:
        """Get all tables used by a profile (upstream sources).

        Args:
            profile_id: Profile ID to query

        Returns:
            List of table names used by this profile
        """
        logger.info(f"Getting upstream tables for profile: {profile_id}")

        if profile_id not in self.graph:
            logger.warning(f"Profile {profile_id} not found in graph")
            return []

        upstream_tables = []

        # Get successors (nodes this profile points to)
        for successor in self.graph.successors(profile_id):
            node_data = self.graph.nodes[successor]
            edge_data = self.graph.get_edge_data(profile_id, successor)

            if (
                node_data.get("node_type") == "table"
                and edge_data.get("edge_type") == "uses_table"
            ):
                upstream_tables.append(successor)

        logger.info(f"Found {len(upstream_tables)} upstream tables")
        return upstream_tables

    def get_downstream_consumers(self, table_name: str) -> List[str]:
        """Get all profiles that consume a table's output.

        Args:
            table_name: Table name to query

        Returns:
            List of profile IDs that use this table as input
        """
        return self.find_profiles_using_table(table_name)

    def get_produced_tables(self, profile_id: str) -> List[str]:
        """Get all tables produced by a profile (output).

        Args:
            profile_id: Profile ID to query

        Returns:
            List of table names produced by this profile
        """
        logger.info(f"Getting produced tables for profile: {profile_id}")

        if profile_id not in self.graph:
            logger.warning(f"Profile {profile_id} not found in graph")
            return []

        produced_tables = []

        for successor in self.graph.successors(profile_id):
            node_data = self.graph.nodes[successor]
            edge_data = self.graph.get_edge_data(profile_id, successor)

            if (
                node_data.get("node_type") == "table"
                and edge_data.get("edge_type") == "produces_table"
            ):
                produced_tables.append(successor)

        logger.info(f"Found {len(produced_tables)} produced tables")
        return produced_tables

    def get_impact_analysis(self, table_name: str) -> Dict[str, Any]:
        """Analyze impact of changing a table.

        Args:
            table_name: Table to analyze

        Returns:
            Dictionary with impact analysis:
            - direct_consumers: Profiles using this table
            - upstream_producers: Profiles producing this table
            - indirect_impact: Profiles affected downstream
        """
        logger.info(f"Running impact analysis for table: {table_name}")

        # Find direct consumers
        direct_consumers = self.find_profiles_using_table(table_name)

        # Find upstream producers
        upstream_producers = []
        matching_tables = [
            node
            for node, data in self.graph.nodes(data=True)
            if data.get("node_type") == "table" and table_name in node
        ]

        for table_node in matching_tables:
            for pred in self.graph.predecessors(table_node):
                node_data = self.graph.nodes[pred]
                edge_data = self.graph.get_edge_data(pred, table_node)
                if (
                    node_data.get("node_type") == "profile"
                    and edge_data.get("edge_type") == "produces_table"
                ):
                    upstream_producers.append(pred)

        # Find indirect impact (profiles that use outputs of direct consumers)
        indirect_impact = set()
        for consumer_profile in direct_consumers:
            produced = self.get_produced_tables(consumer_profile)
            for output_table in produced:
                downstream = self.find_profiles_using_table(output_table)
                indirect_impact.update(downstream)

        # Remove direct consumers from indirect
        indirect_impact = list(indirect_impact - set(direct_consumers))

        impact = {
            "table_name": table_name,
            "direct_consumers": direct_consumers,
            "upstream_producers": upstream_producers,
            "indirect_impact": indirect_impact,
            "total_affected_profiles": len(direct_consumers) + len(indirect_impact),
        }

        logger.info(
            f"Impact analysis complete: {impact['total_affected_profiles']} profiles affected"
        )
        return impact

    def find_profiles_with_similar_tables(
        self, profile_id: str, min_overlap: int = 2
    ) -> List[Tuple[str, int]]:
        """Find profiles that use similar tables (for pattern detection).

        Args:
            profile_id: Profile to compare against
            min_overlap: Minimum number of shared tables (default 2)

        Returns:
            List of tuples (profile_id, overlap_count) sorted by overlap desc
        """
        logger.info(f"Finding profiles with similar tables to {profile_id}")

        if profile_id not in self.graph:
            return []

        # Get tables used by this profile
        source_tables = set(self.get_upstream_tables(profile_id))

        if not source_tables:
            return []

        # Compare with other profiles
        similar_profiles = []

        for node, data in self.graph.nodes(data=True):
            if data.get("node_type") == "profile" and node != profile_id:
                other_tables = set(self.get_upstream_tables(node))
                overlap = len(source_tables & other_tables)

                if overlap >= min_overlap:
                    similar_profiles.append((node, overlap))

        # Sort by overlap descending
        similar_profiles.sort(key=lambda x: x[1], reverse=True)

        logger.info(f"Found {len(similar_profiles)} similar profiles")
        return similar_profiles

    def visualize_lineage(
        self,
        focus_table: Optional[str] = None,
        output_file: str = "lineage_graph.png",
    ) -> None:
        """Generate visualization of the lineage graph.

        Args:
            focus_table: Optional table to highlight in visualization
            output_file: Path to save the visualization
        """
        logger.info(f"Generating lineage visualization (focus: {focus_table})")

        if focus_table:
            # Create subgraph focused on specific table
            nodes_to_include = set()
            matching_tables = [
                node
                for node, data in self.graph.nodes(data=True)
                if data.get("node_type") == "table" and focus_table in node
            ]

            for table_node in matching_tables:
                nodes_to_include.add(table_node)
                nodes_to_include.update(self.graph.predecessors(table_node))
                nodes_to_include.update(self.graph.successors(table_node))

            subgraph = self.graph.subgraph(nodes_to_include)
        else:
            subgraph = self.graph

        # Create layout
        pos = nx.spring_layout(subgraph, k=2, iterations=50)

        # Setup figure
        plt.figure(figsize=(16, 12))

        # Color nodes by type
        node_colors = []
        for node in subgraph.nodes():
            node_type = subgraph.nodes[node].get("node_type", "unknown")
            if node_type == "profile":
                node_colors.append("lightblue")
            elif node_type == "table":
                node_colors.append("lightgreen")
            elif node_type == "extract_job":
                node_colors.append("orange")
            else:
                node_colors.append("gray")

        # Draw nodes
        nx.draw_networkx_nodes(
            subgraph, pos, node_color=node_colors, node_size=3000, alpha=0.8
        )

        # Draw edges with different styles
        uses_edges = [
            (u, v)
            for u, v, d in subgraph.edges(data=True)
            if d.get("edge_type") == "uses_table"
        ]
        produces_edges = [
            (u, v)
            for u, v, d in subgraph.edges(data=True)
            if d.get("edge_type") == "produces_table"
        ]
        other_edges = [
            (u, v)
            for u, v, d in subgraph.edges(data=True)
            if d.get("edge_type") not in ["uses_table", "produces_table"]
        ]

        nx.draw_networkx_edges(subgraph, pos, edgelist=uses_edges, edge_color="blue", arrows=True)
        nx.draw_networkx_edges(
            subgraph, pos, edgelist=produces_edges, edge_color="green", arrows=True, style="dashed"
        )
        nx.draw_networkx_edges(subgraph, pos, edgelist=other_edges, edge_color="gray", arrows=True)

        # Draw labels
        labels = {
            node: subgraph.nodes[node].get("name", node)[:20]
            for node in subgraph.nodes()
        }
        nx.draw_networkx_labels(subgraph, pos, labels, font_size=8)

        # Add legend
        plt.plot([], [], "o", color="lightblue", label="Profile", markersize=10)
        plt.plot([], [], "o", color="lightgreen", label="Table", markersize=10)
        plt.plot([], [], "-", color="blue", label="uses_table")
        plt.plot([], [], "--", color="green", label="produces_table")
        plt.legend(loc="upper left")

        plt.title(
            f"Metadata Lineage Graph{' - Focus: ' + focus_table if focus_table else ''}"
        )
        plt.axis("off")
        plt.tight_layout()

        # Save
        output_path = Path(output_file)
        plt.savefig(output_path, dpi=150, bbox_inches="tight")
        logger.info(f"Visualization saved to {output_path}")

    def get_stats(self) -> Dict[str, int]:
        """Get statistics about the graph.

        Returns:
            Dictionary with counts of nodes and edges by type
        """
        stats = {
            "total_nodes": self.graph.number_of_nodes(),
            "total_edges": self.graph.number_of_edges(),
        }

        # Count nodes by type
        for node, data in self.graph.nodes(data=True):
            node_type = data.get("node_type", "unknown")
            key = f"{node_type}_count"
            stats[key] = stats.get(key, 0) + 1

        # Count edges by type
        for _, _, data in self.graph.edges(data=True):
            edge_type = data.get("edge_type", "unknown")
            key = f"{edge_type}_edges"
            stats[key] = stats.get(key, 0) + 1

        return stats

    def export_to_dict(self) -> Dict[str, Any]:
        """Export graph to dictionary format (for Neptune migration).

        Returns:
            Dictionary with nodes and edges
        """
        return {
            "nodes": [
                {"id": node, **data}
                for node, data in self.graph.nodes(data=True)
            ],
            "edges": [
                {"source": u, "target": v, **data}
                for u, v, data in self.graph.edges(data=True)
            ],
        }
