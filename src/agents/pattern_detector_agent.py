"""Pattern Detector Agent for identifying SQL pattern families.

This agent uses semantic similarity (Vector Store) and structural analysis (Knowledge Graph)
to automatically cluster SQL profiles into pattern families.

Example:
    agent = PatternDetectorAgent(vector_store, knowledge_graph, similarity_threshold=0.70)
    clusters = agent.detect_clusters(profiles)
    # Returns SQLCluster objects grouping similar SQL patterns
"""

from collections import defaultdict
from typing import Dict, List, Set, Tuple

import numpy as np
from loguru import logger

from src.domain.datanet import Profile, SQLCluster
from src.graph.metadata_graph import MetadataGraph
from src.rag.vector_store import SQLVectorStore


class PatternDetectorAgent:
    """Agent that detects SQL pattern families using semantic similarity.

    This agent combines two signals to cluster SQL profiles:
    1. Semantic similarity from Vector Store (SQL code embeddings)
    2. Structural similarity from Knowledge Graph (table overlap)

    The combined signal enables robust pattern detection even when SQL syntax
    varies significantly but implements the same business logic.

    Attributes:
        vector_store: ChromaDB vector store for semantic similarity
        knowledge_graph: NetworkX graph for structural analysis
        similarity_threshold: Minimum similarity score (0-1) to cluster profiles
    """

    def __init__(
        self,
        vector_store: SQLVectorStore,
        knowledge_graph: MetadataGraph,
        similarity_threshold: float = 0.70,
        semantic_weight: float = 0.85,
        structural_weight: float = 0.15,
    ):
        """Initialize Pattern Detector Agent.

        Args:
            vector_store: For semantic similarity search
            knowledge_graph: For table relationship analysis
            similarity_threshold: Minimum similarity to consider profiles related (0-1)
            semantic_weight: Weight for semantic similarity (default: 0.85)
            structural_weight: Weight for structural similarity (default: 0.15)
        """
        self.vector_store = vector_store
        self.knowledge_graph = knowledge_graph
        self.similarity_threshold = similarity_threshold
        self.semantic_weight = semantic_weight
        self.structural_weight = structural_weight
        logger.info(
            f"PatternDetectorAgent initialized with threshold={similarity_threshold}, "
            f"weights=(semantic={semantic_weight}, structural={structural_weight})"
        )

    def detect_clusters(self, profiles: List[Profile]) -> List[SQLCluster]:
        """Detect pattern clusters from a list of SQL profiles.

        Strategy:
        1. Use vector store to find semantic similarity between all profiles
        2. Use knowledge graph to find table overlap
        3. Combine both signals to cluster profiles (70% semantic, 30% structural)
        4. Generate SQLCluster objects with metadata

        Args:
            profiles: List of SQL profiles to cluster

        Returns:
            List of SQLCluster objects, one per detected pattern
        """
        logger.info(f"Detecting clusters from {len(profiles)} profiles")

        if len(profiles) < 2:
            logger.warning("Need at least 2 profiles to detect clusters")
            return []

        # Build similarity matrix using vector store
        similarity_matrix = self._build_similarity_matrix(profiles)

        # Build table overlap matrix using knowledge graph
        table_overlap_matrix = self._build_table_overlap_matrix(profiles)

        # Combine signals using configurable weights
        combined_matrix = (
            self.semantic_weight * similarity_matrix
            + self.structural_weight * table_overlap_matrix
        )

        # Cluster using simple threshold-based approach
        clusters = self._cluster_by_threshold(profiles, combined_matrix)

        # Generate SQLCluster objects
        sql_clusters = self._generate_sql_clusters(clusters, profiles, combined_matrix)

        logger.info(f"Detected {len(sql_clusters)} clusters")
        return sql_clusters

    def _build_similarity_matrix(self, profiles: List[Profile]) -> np.ndarray:
        """Build pairwise semantic similarity matrix using vector store.

        Args:
            profiles: List of profiles to compare

        Returns:
            NxN matrix where matrix[i][j] = semantic similarity between profiles i and j
        """
        logger.debug("Building semantic similarity matrix")
        n = len(profiles)
        matrix = np.zeros((n, n))

        for i in range(n):
            for j in range(i, n):
                if i == j:
                    matrix[i][j] = 1.0
                else:
                    # Get similarity from vector store
                    similar_profiles = self.vector_store.find_similar_to_profile(
                        profiles[i].profile_id, top_k=len(profiles)
                    )

                    # Find similarity score for profile j
                    for profile, score in similar_profiles:
                        if profile.profile_id == profiles[j].profile_id:
                            matrix[i][j] = score
                            matrix[j][i] = score
                            break

        logger.debug(
            f"Similarity matrix built: min={matrix.min():.3f}, max={matrix.max():.3f}, "
            f"mean={matrix.mean():.3f}"
        )
        return matrix

    def _build_table_overlap_matrix(self, profiles: List[Profile]) -> np.ndarray:
        """Build pairwise table overlap matrix (Jaccard similarity).

        Args:
            profiles: List of profiles to compare

        Returns:
            NxN matrix where matrix[i][j] = table overlap (Jaccard) between profiles i and j
        """
        logger.debug("Building table overlap matrix")
        n = len(profiles)
        matrix = np.zeros((n, n))

        for i in range(n):
            for j in range(i, n):
                if i == j:
                    matrix[i][j] = 1.0
                else:
                    # Get tables used by each profile from knowledge graph
                    tables_i = self._get_profile_tables(profiles[i].profile_id)
                    tables_j = self._get_profile_tables(profiles[j].profile_id)

                    # Calculate Jaccard similarity
                    if tables_i and tables_j:
                        intersection = len(tables_i & tables_j)
                        union = len(tables_i | tables_j)
                        jaccard = intersection / union if union > 0 else 0
                        matrix[i][j] = jaccard
                        matrix[j][i] = jaccard

        logger.debug(
            f"Table overlap matrix built: min={matrix.min():.3f}, max={matrix.max():.3f}, "
            f"mean={matrix.mean():.3f}"
        )
        return matrix

    def _get_profile_tables(self, profile_id: str) -> Set[str]:
        """Get set of tables used by a profile from knowledge graph.

        Args:
            profile_id: Profile ID to get tables for

        Returns:
            Set of normalized table names (lowercase, schema removed)
        """
        tables = set()

        # Get from knowledge graph
        if self.knowledge_graph.graph.has_node(profile_id):
            for successor in self.knowledge_graph.graph.successors(profile_id):
                node_data = self.knowledge_graph.graph.nodes[successor]
                if node_data.get("type") == "table":
                    # Normalize table name (remove schema if present, lowercase)
                    table_name = successor.split(".")[-1]
                    tables.add(table_name.lower())

        return tables

    def _cluster_by_threshold(
        self, profiles: List[Profile], similarity_matrix: np.ndarray
    ) -> List[List[int]]:
        """Simple threshold-based clustering algorithm.

        Algorithm:
        1. Start with first unclustered profile
        2. Find all profiles with similarity >= threshold
        3. Create cluster
        4. Repeat until all profiles clustered

        Args:
            profiles: List of profiles to cluster
            similarity_matrix: Pairwise similarity scores

        Returns:
            List of clusters, where each cluster is a list of profile indices
        """
        logger.debug(f"Clustering with threshold={self.similarity_threshold}")
        n = len(profiles)
        clustered = set()
        clusters = []

        for i in range(n):
            if i in clustered:
                continue

            # Start new cluster with profile i
            cluster = [i]
            clustered.add(i)

            # Find all profiles similar to i
            for j in range(n):
                if (
                    j not in clustered
                    and similarity_matrix[i][j] >= self.similarity_threshold
                ):
                    cluster.append(j)
                    clustered.add(j)

            clusters.append(cluster)

        logger.debug(f"Created {len(clusters)} clusters: {[len(c) for c in clusters]}")
        return clusters

    def _generate_sql_clusters(
        self,
        clusters: List[List[int]],
        profiles: List[Profile],
        similarity_matrix: np.ndarray,
    ) -> List[SQLCluster]:
        """Generate SQLCluster objects from cluster indices.

        Args:
            clusters: List of clusters (each cluster is list of profile indices)
            profiles: Original list of profiles
            similarity_matrix: Pairwise similarity scores

        Returns:
            List of SQLCluster domain objects
        """
        logger.debug("Generating SQLCluster objects")
        sql_clusters = []

        for idx, cluster_indices in enumerate(clusters):
            cluster_profiles = [profiles[i] for i in cluster_indices]

            # Analyze cluster to extract common pattern
            pattern_name = self._identify_pattern(cluster_profiles)
            common_tables = self._find_common_tables(cluster_profiles)
            common_logic = self._extract_common_logic(cluster_profiles)
            variations = self._analyze_variations(cluster_profiles)

            # Calculate average similarity within cluster
            similarity_scores = []
            for i in range(len(cluster_indices)):
                for j in range(i + 1, len(cluster_indices)):
                    score = similarity_matrix[cluster_indices[i]][cluster_indices[j]]
                    similarity_scores.append(score)

            avg_similarity = np.mean(similarity_scores) if similarity_scores else 1.0

            # Create SQLCluster object
            sql_cluster = SQLCluster(
                cluster_id=f"CLUSTER_{idx + 1:03d}",
                cluster_name=pattern_name,
                profile_ids=[p.profile_id for p in cluster_profiles],
                shared_pattern=pattern_name,
                common_tables=common_tables,
                common_logic=common_logic,
                variations=variations,
                similarity_score=float(avg_similarity),
            )

            sql_clusters.append(sql_cluster)
            logger.info(
                f"Created cluster {sql_cluster.cluster_id}: {pattern_name} "
                f"({len(cluster_profiles)} profiles, similarity={avg_similarity:.3f})"
            )

        return sql_clusters

    def _identify_pattern(self, profiles: List[Profile]) -> str:
        """Identify the common pattern name from profile names.

        Args:
            profiles: List of profiles in cluster

        Returns:
            Pattern name (e.g., "revenue_cycle_aggregation")
        """
        # Extract common words from profile names
        name_parts = [set(p.name.lower().split("_")) for p in profiles]
        common_parts = set.intersection(*name_parts) if name_parts else set()

        # Identify specific known patterns
        if "revenue" in common_parts and "cycle" in common_parts:
            return "revenue_cycle_aggregation"
        elif "daily" in common_parts and "agg" in common_parts:
            return "daily_aggregation"
        elif "snapshot" in common_parts:
            return "snapshot_pattern"
        elif "incremental" in common_parts:
            return "incremental_load"
        else:
            # Generic name based on common words
            common_words = sorted(list(common_parts))[:3]
            return "_".join(common_words) if common_words else "unknown_pattern"

    def _find_common_tables(self, profiles: List[Profile]) -> List[str]:
        """Find tables used by all profiles in cluster.

        Args:
            profiles: List of profiles in cluster

        Returns:
            Sorted list of common table names
        """
        if not profiles:
            return []

        # Get tables for each profile
        profile_tables = [self._get_profile_tables(p.profile_id) for p in profiles]

        # Find intersection
        common_tables = set.intersection(*profile_tables) if profile_tables else set()

        return sorted(list(common_tables))

    def _extract_common_logic(self, profiles: List[Profile]) -> str:
        """Extract common SQL logic patterns from cluster.

        Args:
            profiles: List of profiles in cluster

        Returns:
            Comma-separated list of logic patterns
        """
        patterns = []

        # Check for GROUP BY (aggregation pattern)
        if all("GROUP BY" in p.sql_code.upper() for p in profiles):
            patterns.append("aggregation")

        # Check for CASE statements (conditional logic)
        if all("CASE" in p.sql_code.upper() for p in profiles):
            patterns.append("conditional_logic")

        # Check for JOIN operations
        if all("JOIN" in p.sql_code.upper() for p in profiles):
            patterns.append("multi_table_join")

        # Check for window functions
        if any("OVER" in p.sql_code.upper() for p in profiles):
            patterns.append("window_functions")

        # Check for CTEs
        if any("WITH" in p.sql_code.upper() for p in profiles):
            patterns.append("common_table_expressions")

        # Check for UNION
        if any("UNION" in p.sql_code.upper() for p in profiles):
            patterns.append("union_operations")

        return ", ".join(patterns) if patterns else "unknown_logic"

    def _analyze_variations(self, profiles: List[Profile]) -> Dict[str, any]:
        """Analyze how profiles vary within the cluster.

        Args:
            profiles: List of profiles in cluster

        Returns:
            Dictionary with variation metadata
        """
        # Extract entity types from profile names
        entity_types = []
        for p in profiles:
            parts = p.name.split("_")
            if parts:
                entity_types.append(parts[0])

        variations = {
            "entity_types": list(set(entity_types)),
            "output_tables": list(set([t for p in profiles for t in p.output_tables])),
            "profile_count": len(profiles),
            "sql_line_counts": [p.sql_line_count for p in profiles],
        }

        return variations
