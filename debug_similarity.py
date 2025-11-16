#!/usr/bin/env python3
"""Debug script to inspect actual similarity scores between RCA profiles.

This script shows:
1. Vector Store collection stats (how many embeddings exist)
2. Raw similarity matrix values (semantic + structural)
3. Why clustering produces 10 clusters instead of 1
"""

import json
import sys
from pathlib import Path

import numpy as np
from dotenv import load_dotenv
from rich.console import Console
from rich.table import Table

# Load environment variables
load_dotenv()

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from src.agents.pattern_detector_agent import PatternDetectorAgent
from src.domain.datanet import Profile
from src.graph.metadata_graph import MetadataGraph
from src.rag.vector_store import SQLVectorStore

console = Console()


def main():
    """Debug similarity computation."""
    console.print("\n[bold blue]🔍 Debug: Similarity Matrix Analysis[/bold blue]\n")

    # Initialize storage layers
    console.print("[yellow]Initializing storage layers...[/yellow]")
    vector_store = SQLVectorStore()
    knowledge_graph = MetadataGraph()

    # Check Vector Store stats BEFORE loading
    console.print("\n[cyan]Vector Store Stats (BEFORE loading):[/cyan]")
    try:
        collection = vector_store.collection
        count = collection.count()
        console.print(f"  Items in collection: {count}")
    except Exception as e:
        console.print(f"  Error: {e}")

    # Load profiles
    console.print("\n[yellow]Loading SQL profiles...[/yellow]")
    profiles_file = Path("data/mock_datanet/profiles.json")
    with open(profiles_file) as f:
        profiles_data = json.load(f)

    profiles = []
    sql_base_path = Path("data/sample_sql/rca_family")

    for p_data in profiles_data[:5]:  # Load only first 5 for faster debug
        sql_file = sql_base_path / p_data["sql_file"]

        if not sql_file.exists():
            console.print(f"[red]❌ SQL file not found: {sql_file}[/red]")
            continue

        with open(sql_file) as f:
            sql_code = f.read()

        profile = Profile(
            profile_id=p_data["profile_id"],
            name=p_data["name"],
            sql_code=sql_code,
            extract_job_id=p_data["extract_job_id"],
            output_tables=p_data["output_tables"],
        )
        profiles.append(profile)

        # Add to storage layers
        console.print(f"  Loading {profile.name}...")
        vector_store.add_profile(profile)
        knowledge_graph.add_profile(profile, parse_sql=True)

    console.print(f"\n[green]✅ Loaded {len(profiles)} profiles[/green]")

    # Check Vector Store stats AFTER loading
    console.print("\n[cyan]Vector Store Stats (AFTER loading):[/cyan]")
    try:
        count = collection.count()
        console.print(f"  Items in collection: {count}")
    except Exception as e:
        console.print(f"  Error: {e}")

    # Initialize agent
    console.print("\n[yellow]Initializing Pattern Detector...[/yellow]")
    agent = PatternDetectorAgent(
        vector_store=vector_store,
        knowledge_graph=knowledge_graph,
        similarity_threshold=0.65,
        semantic_weight=0.85,
        structural_weight=0.15,
    )

    # Build similarity matrices manually to inspect
    console.print("\n[bold blue]Building Similarity Matrices[/bold blue]\n")

    # Semantic similarity
    console.print("[cyan]1. Semantic Similarity Matrix (Vector Store):[/cyan]")
    semantic_matrix = agent._build_similarity_matrix(profiles)

    semantic_table = Table(title="Semantic Similarity Scores", show_header=True)
    semantic_table.add_column("", style="cyan", width=6)
    for i in range(len(profiles)):
        semantic_table.add_column(f"P{i}", style="yellow", width=6)

    for i in range(len(profiles)):
        row = [f"P{i}"]
        for j in range(len(profiles)):
            row.append(f"{semantic_matrix[i][j]:.3f}")
        semantic_table.add_row(*row)

    console.print(semantic_table)
    console.print(
        f"  Min: {semantic_matrix.min():.3f}, Max: {semantic_matrix.max():.3f}, "
        f"Mean: {semantic_matrix.mean():.3f}"
    )

    # Test individual similarity query
    console.print("\n[cyan]Testing individual similarity query:[/cyan]")
    test_results = vector_store.find_similar_to_profile(profiles[0].profile_id, top_k=5)
    console.print(f"  Query: {profiles[0].name}")
    console.print(f"  Results returned: {len(test_results)}")
    for profile, score in test_results:
        console.print(f"    {profile.name}: {score:.3f}")

    # Structural similarity
    console.print("\n[cyan]2. Structural Similarity Matrix (Table Overlap):[/cyan]")
    structural_matrix = agent._build_table_overlap_matrix(profiles)

    structural_table = Table(title="Table Overlap (Jaccard) Scores", show_header=True)
    structural_table.add_column("", style="cyan", width=6)
    for i in range(len(profiles)):
        structural_table.add_column(f"P{i}", style="yellow", width=6)

    for i in range(len(profiles)):
        row = [f"P{i}"]
        for j in range(len(profiles)):
            row.append(f"{structural_matrix[i][j]:.3f}")
        structural_table.add_row(*row)

    console.print(structural_table)
    console.print(
        f"  Min: {structural_matrix.min():.3f}, Max: {structural_matrix.max():.3f}, "
        f"Mean: {structural_matrix.mean():.3f}"
    )

    # Show tables for each profile
    console.print("\n[cyan]Tables used by each profile:[/cyan]")
    for i, profile in enumerate(profiles):
        tables = agent._get_profile_tables(profile.profile_id)
        console.print(f"  P{i} ({profile.name}): {tables}")

    # Combined similarity
    console.print("\n[cyan]3. Combined Similarity Matrix (85% semantic + 15% structural):[/cyan]")
    combined_matrix = 0.85 * semantic_matrix + 0.15 * structural_matrix

    combined_table = Table(title="Combined Similarity Scores", show_header=True)
    combined_table.add_column("", style="cyan", width=6)
    for i in range(len(profiles)):
        combined_table.add_column(f"P{i}", style="yellow", width=6)

    for i in range(len(profiles)):
        row = [f"P{i}"]
        for j in range(len(profiles)):
            score = combined_matrix[i][j]
            # Highlight scores above threshold
            if score >= 0.65 and i != j:
                row.append(f"[green]{score:.3f}[/green]")
            else:
                row.append(f"{score:.3f}")
        combined_table.add_row(*row)

    console.print(combined_table)
    console.print(
        f"  Min: {combined_matrix.min():.3f}, Max: {combined_matrix.max():.3f}, "
        f"Mean: {combined_matrix.mean():.3f}"
    )
    console.print(f"  Threshold: 0.65")

    # Count pairs above threshold
    above_threshold = 0
    for i in range(len(profiles)):
        for j in range(i + 1, len(profiles)):
            if combined_matrix[i][j] >= 0.65:
                above_threshold += 1
                console.print(
                    f"  [green]✓ P{i} ↔ P{j}: {combined_matrix[i][j]:.3f} (above threshold)[/green]"
                )

    console.print(
        f"\n[yellow]Pairs above threshold (0.65): {above_threshold} / {len(profiles) * (len(profiles) - 1) // 2}[/yellow]"
    )

    # Run clustering
    console.print("\n[bold blue]Running Clustering Algorithm[/bold blue]\n")
    clusters = agent.detect_clusters(profiles)

    console.print(f"[yellow]Clusters detected: {len(clusters)}[/yellow]")
    for cluster in clusters:
        console.print(
            f"  Cluster {cluster.cluster_id}: {len(cluster.profile_ids)} profiles "
            f"(similarity: {cluster.similarity_score:.3f})"
        )
        for pid in cluster.profile_ids:
            profile = next((p for p in profiles if p.profile_id == pid), None)
            if profile:
                console.print(f"    - {profile.name}")

    # Diagnosis
    console.print("\n[bold blue]🔎 Diagnosis[/bold blue]\n")

    if above_threshold == 0:
        console.print(
            "[red]❌ Problem: No profile pairs have similarity ≥ 0.65[/red]"
        )
        console.print("[yellow]Possible causes:[/yellow]")
        console.print("  1. Vector Store not returning similarity scores (empty collection?)")
        console.print("  2. Profiles use completely different tables (Jaccard = 0)")
        console.print("  3. SQL code too different for semantic similarity")
        console.print("  4. Threshold too high (try lowering to 0.50)")
    else:
        console.print(
            f"[green]✓ Found {above_threshold} similar pairs above threshold[/green]"
        )
        console.print("[yellow]Expected: All profiles should cluster together[/yellow]")


if __name__ == "__main__":
    main()
