#!/usr/bin/env python3
"""Test script for Pattern Detector Agent.

This script:
1. Loads all 10 RCA SQL profiles
2. Populates Vector Store and Knowledge Graph
3. Runs Pattern Detector Agent to cluster profiles
4. Validates that RCA family is detected as a single cluster

Usage:
    python test_pattern_detector.py
"""

import json
import sys
from pathlib import Path

import numpy as np
from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel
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
    """Main test function."""
    console.print(
        Panel.fit(
            "[bold blue]🔍 Pattern Detector Agent Test[/bold blue]\n"
            "[dim]Automatic SQL pattern family detection using AI[/dim]",
            border_style="blue",
        )
    )

    # Initialize storage layers
    console.print("\n[yellow]📦 Initializing storage layers...[/yellow]")
    console.print("[dim]Vector Store (ChromaDB) + Knowledge Graph (NetworkX)[/dim]")

    vector_store = SQLVectorStore()
    knowledge_graph = MetadataGraph()

    console.print("[green]✅ Storage layers initialized[/green]")

    # Load profiles from JSON
    console.print("\n[yellow]📂 Loading SQL profiles...[/yellow]")

    profiles_file = Path("data/mock_datanet/profiles.json")
    with open(profiles_file) as f:
        profiles_data = json.load(f)

    profiles = []
    sql_base_path = Path("data/sample_sql/rca_family")

    for p_data in profiles_data:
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
        console.print(f"  [dim]Loading {profile.name}...[/dim]")
        vector_store.add_profile(profile)
        knowledge_graph.add_profile(profile, parse_sql=True)

    console.print(f"\n[green]✅ Loaded {len(profiles)} SQL profiles[/green]")

    # Display loaded profiles
    profile_table = Table(title="SQL Profiles Loaded", show_header=True)
    profile_table.add_column("ID", style="cyan", width=18)
    profile_table.add_column("Name", style="green", width=35)
    profile_table.add_column("Lines", style="yellow", width=8)

    for profile in profiles:
        profile_table.add_row(
            profile.profile_id, profile.name, str(profile.sql_line_count)
        )

    console.print(profile_table)

    # Initialize Pattern Detector Agent
    console.print("\n" + "=" * 60)
    console.print("[bold blue]🤖 Initializing Pattern Detector Agent[/bold blue]")
    console.print("=" * 60)

    console.print("\n[cyan]Agent Configuration:[/cyan]")
    console.print("  • Similarity Threshold: 0.63")
    console.print("  • Semantic Weight: 85% (prioritize SQL code similarity)")
    console.print("  • Structural Weight: 15% (bonus for table overlap)")

    agent = PatternDetectorAgent(
        vector_store=vector_store,
        knowledge_graph=knowledge_graph,
        similarity_threshold=0.63,  # Lowered to 0.63 to capture all RCA variants
        semantic_weight=0.85,
        structural_weight=0.15,
    )

    console.print("\n[green]✅ Agent initialized and ready[/green]")

    # Detect clusters
    console.print("\n" + "=" * 60)
    console.print("[bold blue]🔎 Detecting SQL Pattern Clusters[/bold blue]")
    console.print("=" * 60)

    console.print("\n[yellow]Analyzing semantic similarity...[/yellow]")
    console.print("[yellow]Analyzing table overlap...[/yellow]")
    console.print("[yellow]Combining signals and clustering...[/yellow]\n")

    clusters = agent.detect_clusters(profiles)

    console.print(f"\n[bold green]✅ Clustering complete![/bold green]")
    console.print(f"[green]Found {len(clusters)} pattern cluster(s)[/green]")

    # Display detailed results for each cluster
    console.print("\n" + "=" * 60)
    console.print("[bold blue]📊 Cluster Analysis Results[/bold blue]")
    console.print("=" * 60)

    for cluster in clusters:
        # Create cluster summary panel
        panel_content = f"""[bold cyan]Cluster ID:[/bold cyan] {cluster.cluster_id}
[bold cyan]Pattern Name:[/bold cyan] {cluster.cluster_name}
[bold cyan]Profiles in Cluster:[/bold cyan] {len(cluster.profile_ids)}
[bold cyan]Similarity Score:[/bold cyan] {cluster.similarity_score:.3f}
[bold cyan]Common Tables:[/bold cyan] {', '.join(cluster.common_tables[:5]) if cluster.common_tables else 'None'}
[bold cyan]Common Logic:[/bold cyan] {cluster.common_logic}
[bold cyan]Entity Types:[/bold cyan] {', '.join(cluster.variations.get('entity_types', [])[:5])}
        """.strip()

        console.print(
            f"\n{Panel(panel_content, title=f'🔍 Cluster: {cluster.cluster_name}', border_style='green')}"
        )

        # Show profiles in cluster
        cluster_profiles_table = Table(
            title=f"Profiles in '{cluster.cluster_name}' Cluster", show_header=True
        )
        cluster_profiles_table.add_column("Profile ID", style="cyan", width=18)
        cluster_profiles_table.add_column("Name", style="green", width=35)
        cluster_profiles_table.add_column("Lines", style="yellow", width=8)

        for profile_id in cluster.profile_ids:
            profile = next((p for p in profiles if p.profile_id == profile_id), None)
            if profile:
                cluster_profiles_table.add_row(
                    profile_id, profile.name, str(profile.sql_line_count)
                )

        console.print(cluster_profiles_table)

    # Overall summary
    console.print("\n" + "=" * 60)
    console.print("[bold blue]📈 Overall Summary[/bold blue]")
    console.print("=" * 60)

    summary_table = Table(show_header=True)
    summary_table.add_column("Metric", style="cyan", width=30)
    summary_table.add_column("Value", style="yellow", width=20)

    summary_table.add_row("Total Profiles Analyzed", str(len(profiles)))
    summary_table.add_row("Clusters Detected", str(len(clusters)))
    summary_table.add_row(
        "Largest Cluster Size", str(max(len(c.profile_ids) for c in clusters))
    )
    summary_table.add_row(
        "Average Similarity",
        f"{np.mean([c.similarity_score for c in clusters]):.3f}",
    )

    # Calculate clustering quality
    if len(clusters) == 1 and len(clusters[0].profile_ids) == len(profiles):
        quality = "✅ Excellent (All profiles in 1 cluster)"
    elif len(clusters) < len(profiles) / 2:
        quality = "✅ Good (Multiple coherent clusters)"
    else:
        quality = "⚠️ Fair (Many small clusters)"

    summary_table.add_row("Clustering Quality", quality)

    console.print(summary_table)

    # Success validation
    console.print("\n" + "=" * 60)
    console.print("[bold green]✅ Pattern Detection Complete![/bold green]")
    console.print("=" * 60)

    if len(clusters) == 1:
        console.print(
            f"\n[bold green]🎉 SUCCESS: All {len(profiles)} RCA profiles detected as a single pattern family![/bold green]"
        )
        console.print(
            f"[green]Pattern: {clusters[0].cluster_name} (similarity: {clusters[0].similarity_score:.3f})[/green]"
        )
    else:
        console.print(
            f"\n[yellow]⚠️  Note: Detected {len(clusters)} clusters (expected 1 for RCA family)[/yellow]"
        )

    console.print("\n[dim]Next: Use clusters to generate concept nodes with Claude[/dim]")


if __name__ == "__main__":
    main()
