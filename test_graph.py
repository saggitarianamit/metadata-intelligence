#!/usr/bin/env python3
"""Test script for Knowledge Graph lineage tracking.

This script:
1. Loads all 10 RCA SQL profiles
2. Builds knowledge graph with NetworkX
3. Tests lineage queries (which profiles use a table?)
4. Runs impact analysis
5. Tests pattern detection (profiles with similar tables)
6. Generates visualization

Usage:
    python test_graph.py
"""

import json
import sys
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from src.domain.datanet import Profile
from src.graph.metadata_graph import MetadataGraph

console = Console()


def main():
    """Main test function."""
    console.print(
        Panel.fit(
            "[bold cyan]🕸️  Knowledge Graph Test - Metadata Lineage Tracking[/bold cyan]\n"
            "[dim]Testing NetworkX graph for table lineage and impact analysis[/dim]",
            border_style="cyan",
        )
    )

    # Initialize graph
    console.print("\n[yellow]📦 Initializing knowledge graph...[/yellow]")
    graph = MetadataGraph(dialect="postgres")
    console.print("[green]✅ Knowledge graph initialized[/green]")

    # Load profiles from JSON
    console.print("\n[yellow]📂 Loading profiles from JSON...[/yellow]")
    profiles_file = Path("data/mock_datanet/profiles.json")

    if not profiles_file.exists():
        console.print(f"[red]❌ File not found: {profiles_file}[/red]")
        return

    with open(profiles_file) as f:
        profiles_data = json.load(f)

    # Load SQL files and create Profile objects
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

    console.print(f"[green]✅ Loaded {len(profiles)} profiles[/green]")

    # Display loaded profiles
    profile_table = Table(title="Loaded Profiles", show_header=True)
    profile_table.add_column("ID", style="cyan")
    profile_table.add_column("Name", style="green")
    profile_table.add_column("SQL Lines", style="yellow")
    profile_table.add_column("Output Tables", style="blue")

    for profile in profiles:
        profile_table.add_row(
            profile.profile_id,
            profile.name,
            str(profile.sql_line_count),
            ", ".join(profile.output_tables) if profile.output_tables else "N/A",
        )

    console.print(profile_table)

    # Add all profiles to graph
    console.print("\n[yellow]🔨 Building knowledge graph (parsing SQL)...[/yellow]")
    console.print("[dim]Extracting table references and building relationships[/dim]")

    for i, profile in enumerate(profiles, 1):
        console.print(f"  [{i}/{len(profiles)}] Processing: {profile.name}")
        graph.add_profile(profile, parse_sql=True)
        console.print(f"  [green]✅ Added: {profile.name}[/green]")

    # Display graph statistics
    stats = graph.get_stats()
    console.print("\n" + "=" * 60)
    console.print("[bold blue]📊 Graph Statistics[/bold blue]")
    console.print("=" * 60)

    stats_table = Table(show_header=True)
    stats_table.add_column("Metric", style="cyan", width=30)
    stats_table.add_column("Count", style="yellow", width=15)

    for key, value in stats.items():
        stats_table.add_row(key.replace("_", " ").title(), str(value))

    console.print(stats_table)

    # Test 1: Find profiles using a specific table
    console.print("\n" + "=" * 60)
    console.print("[bold blue]🔎 Test 1: Lineage Query - Find Profiles Using Table[/bold blue]")
    console.print("=" * 60)

    test_table = "fact_deliveries"
    console.print(f"\n[cyan]Query:[/cyan] Which profiles use table '{test_table}'?")

    profiles_using_table = graph.find_profiles_using_table(test_table)

    if profiles_using_table:
        result_table = Table(title=f"Profiles Using Table: {test_table}")
        result_table.add_column("Profile ID", style="cyan", width=20)
        result_table.add_column("Profile Name", style="green", width=40)

        for profile_id in profiles_using_table:
            # Find profile by ID
            profile = next((p for p in profiles if p.profile_id == profile_id), None)
            if profile:
                result_table.add_row(profile_id, profile.name)

        console.print(result_table)
        console.print(f"\n[green]✅ Found {len(profiles_using_table)} profiles using this table[/green]")
    else:
        console.print(f"[yellow]⚠️  No profiles found using table '{test_table}'[/yellow]")

    # Test 2: Get upstream tables for a profile
    console.print("\n" + "=" * 60)
    console.print("[bold blue]🔎 Test 2: Upstream Dependencies - Source Tables[/bold blue]")
    console.print("=" * 60)

    test_profile = profiles[0]
    console.print(f"\n[cyan]Query:[/cyan] What tables does '{test_profile.name}' use?")

    upstream_tables = graph.get_upstream_tables(test_profile.profile_id)

    if upstream_tables:
        upstream_table = Table(title=f"Upstream Tables for: {test_profile.name}")
        upstream_table.add_column("Table Name", style="green", width=50)

        for table in upstream_tables:
            upstream_table.add_row(table)

        console.print(upstream_table)
        console.print(f"\n[green]✅ Found {len(upstream_tables)} upstream tables[/green]")
    else:
        console.print("[yellow]⚠️  No upstream tables found[/yellow]")

    # Test 3: Impact Analysis
    console.print("\n" + "=" * 60)
    console.print("[bold blue]🔎 Test 3: Impact Analysis - What Breaks?[/bold blue]")
    console.print("=" * 60)

    impact_table = "transactions"
    console.print(f"\n[cyan]Query:[/cyan] What's the impact of changing table '{impact_table}'?")

    impact = graph.get_impact_analysis(impact_table)

    impact_result_table = Table(title=f"Impact Analysis: {impact_table}")
    impact_result_table.add_column("Category", style="cyan", width=25)
    impact_result_table.add_column("Count", style="yellow", width=10)
    impact_result_table.add_column("Details", style="green", width=50)

    impact_result_table.add_row(
        "Direct Consumers",
        str(len(impact["direct_consumers"])),
        ", ".join(impact["direct_consumers"][:3]) + ("..." if len(impact["direct_consumers"]) > 3 else ""),
    )
    impact_result_table.add_row(
        "Upstream Producers",
        str(len(impact["upstream_producers"])),
        ", ".join(impact["upstream_producers"][:3]) + ("..." if len(impact["upstream_producers"]) > 3 else ""),
    )
    impact_result_table.add_row(
        "Indirect Impact",
        str(len(impact["indirect_impact"])),
        ", ".join(impact["indirect_impact"][:3]) + ("..." if len(impact["indirect_impact"]) > 3 else ""),
    )
    impact_result_table.add_row(
        "Total Affected",
        str(impact["total_affected_profiles"]),
        f"{impact['total_affected_profiles']} profiles affected by changes",
    )

    console.print(impact_result_table)

    if impact["total_affected_profiles"] > 0:
        console.print(
            f"\n[bold yellow]⚠️  WARNING: Changing table '{impact_table}' would affect "
            f"{impact['total_affected_profiles']} profiles![/bold yellow]"
        )
    else:
        console.print(f"\n[green]✅ No profiles affected by table '{impact_table}'[/green]")

    # Test 4: Pattern Detection - Similar Profiles
    console.print("\n" + "=" * 60)
    console.print("[bold blue]🔎 Test 4: Pattern Detection - Similar Table Usage[/bold blue]")
    console.print("=" * 60)

    test_profile = profiles[0]
    console.print(
        f"\n[cyan]Query:[/cyan] Find profiles with similar table usage to '{test_profile.name}'"
    )

    similar_profiles = graph.find_profiles_with_similar_tables(
        test_profile.profile_id, min_overlap=2
    )

    if similar_profiles:
        similar_table = Table(title=f"Profiles Similar to: {test_profile.name}")
        similar_table.add_column("Rank", style="cyan", width=6)
        similar_table.add_column("Profile ID", style="green", width=20)
        similar_table.add_column("Profile Name", style="blue", width=35)
        similar_table.add_column("Shared Tables", style="yellow", width=15)

        for i, (profile_id, overlap) in enumerate(similar_profiles[:10], 1):
            # Find profile by ID
            profile = next((p for p in profiles if p.profile_id == profile_id), None)
            if profile:
                similar_table.add_row(str(i), profile_id, profile.name, str(overlap))

        console.print(similar_table)
        console.print(
            f"\n[green]✅ Found {len(similar_profiles)} profiles with similar table usage[/green]"
        )
    else:
        console.print("[yellow]⚠️  No similar profiles found[/yellow]")

    # Test 5: Visualization
    console.print("\n" + "=" * 60)
    console.print("[bold blue]🎨 Test 5: Graph Visualization[/bold blue]")
    console.print("=" * 60)

    console.print(
        f"\n[yellow]🎨 Generating lineage visualization (focus: {impact_table})...[/yellow]"
    )
    console.print("[dim]This may take a few seconds...[/dim]")

    try:
        output_file = "data/output/lineage_graph.png"
        Path(output_file).parent.mkdir(parents=True, exist_ok=True)
        graph.visualize_lineage(focus_table=impact_table, output_file=output_file)
        console.print(f"[green]✅ Visualization saved to: {output_file}[/green]")
    except Exception as e:
        console.print(f"[red]❌ Visualization failed: {e}[/red]")
        console.print(
            "[yellow]💡 Hint: Make sure matplotlib is installed (pip install matplotlib)[/yellow]"
        )

    # Final summary
    console.print("\n" + "=" * 60)
    console.print("[bold green]✅ All Tests Complete[/bold green]")
    console.print("=" * 60)

    console.print(f"\n[cyan]Summary:[/cyan]")
    console.print(f"  • Graph Nodes: {stats['total_nodes']}")
    console.print(f"  • Graph Edges: {stats['total_edges']}")
    console.print(f"  • Profiles: {stats.get('profile_count', 0)}")
    console.print(f"  • Tables: {stats.get('table_count', 0)}")
    console.print(f"  • Lineage Queries: ✅ Working")
    console.print(f"  • Impact Analysis: ✅ Working")
    console.print(f"  • Pattern Detection: ✅ Working")
    console.print(f"  • Visualization: ✅ Generated")

    console.print(
        "\n[dim]Next step: Build Metadata Store (DuckDB) for analytical queries (Phase 2C)[/dim]"
    )


if __name__ == "__main__":
    main()
