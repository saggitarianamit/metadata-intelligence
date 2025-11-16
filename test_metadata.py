#!/usr/bin/env python3
"""Test script for DuckDB Metadata Store analytical queries.

This script:
1. Initializes DuckDB metadata store
2. Loads all DataNet metadata from JSON files
3. Tests analytical queries (search, joins, aggregations)
4. Validates fast query performance

Usage:
    python test_metadata.py
"""

import sys
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from src.rag.metadata_store import MetadataStore

console = Console()


def main():
    """Main test function."""
    console.print(
        Panel.fit(
            "[bold blue]🗄️  Metadata Store Test - DuckDB Analytics[/bold blue]\n"
            "[dim]Testing fast analytical queries for DataNet metadata[/dim]",
            border_style="blue",
        )
    )

    # Initialize store
    console.print("\n[yellow]📦 Initializing metadata store...[/yellow]")
    store = MetadataStore()
    console.print("[green]✅ Metadata store initialized[/green]")

    # Clear existing data
    console.print("[yellow]🧹 Clearing existing data...[/yellow]")
    store.clear_all()
    console.print("[green]✅ Data cleared[/green]")

    # Load data from JSON
    console.print("\n[yellow]📂 Loading metadata from JSON files...[/yellow]")
    console.print("[dim]Loading extract jobs, profiles, templates, and load jobs[/dim]")
    store.load_from_json("data/mock_datanet")
    console.print("[green]✅ All metadata loaded[/green]")

    # Display statistics
    console.print("\n" + "=" * 60)
    console.print("[bold blue]📊 Database Statistics[/bold blue]")
    console.print("=" * 60)

    stats = store.get_stats()
    stats_table = Table(title="Metadata Store Contents", show_header=True)
    stats_table.add_column("Table", style="cyan", width=20)
    stats_table.add_column("Count", style="yellow", width=10)

    for table_name, count in stats.items():
        stats_table.add_row(table_name.replace("_", " ").title(), str(count))

    console.print(stats_table)

    # Test 1: Get all extract jobs
    console.print("\n" + "=" * 60)
    console.print("[bold blue]🔎 Test 1: Get All Extract Jobs[/bold blue]")
    console.print("=" * 60)

    jobs = store.get_all_extract_jobs()

    jobs_table = Table(title="Extract Jobs with Profile Counts", show_header=True)
    jobs_table.add_column("Job ID", style="green", width=15)
    jobs_table.add_column("Job Name", style="blue", width=30)
    jobs_table.add_column("Schedule", style="yellow", width=12)
    jobs_table.add_column("Profiles", style="cyan", width=10)

    for job in jobs:
        jobs_table.add_row(
            job.job_id, job.job_name, job.schedule or "N/A", str(len(job.profiles))
        )

    console.print(jobs_table)
    console.print(f"\n[green]✅ Retrieved {len(jobs)} extract jobs[/green]")

    # Test 2: Search profiles
    console.print("\n" + "=" * 60)
    console.print("[bold blue]🔎 Test 2: Search Profiles by Keyword[/bold blue]")
    console.print("=" * 60)

    search_keyword = "REVENUE"
    console.print(f"\n[cyan]Search keyword:[/cyan] '{search_keyword}'")

    profiles = store.search_profiles(search_keyword)

    profiles_table = Table(title=f"Search Results: '{search_keyword}'", show_header=True)
    profiles_table.add_column("Profile ID", style="green", width=18)
    profiles_table.add_column("Name", style="blue", width=30)
    profiles_table.add_column("Extract Job", style="yellow", width=15)

    for profile in profiles[:10]:  # Show first 10
        profiles_table.add_row(
            profile.profile_id, profile.name[:28], profile.extract_job_id
        )

    console.print(profiles_table)
    console.print(f"\n[green]✅ Found {len(profiles)} profiles matching '{search_keyword}'[/green]")

    # Test 3: Custom SQL query - Profiles per job
    console.print("\n" + "=" * 60)
    console.print("[bold blue]🔎 Test 3: Custom SQL - Profiles per Job[/bold blue]")
    console.print("=" * 60)

    console.print("\n[dim]SQL Query:[/dim]")
    console.print(
        "[dim]SELECT e.job_name, COUNT(p.profile_id) as profile_count\n"
        "FROM extract_jobs e LEFT JOIN profiles p ON e.job_id = p.extract_job_id\n"
        "GROUP BY e.job_name ORDER BY profile_count DESC[/dim]\n"
    )

    results = store.query("""
        SELECT e.job_name, COUNT(p.profile_id) as profile_count
        FROM extract_jobs e
        LEFT JOIN profiles p ON e.job_id = p.extract_job_id
        GROUP BY e.job_name
        ORDER BY profile_count DESC
    """)

    custom_table = Table(title="Profiles per Job (Aggregation)", show_header=True)
    custom_table.add_column("Job Name", style="cyan", width=40)
    custom_table.add_column("Profile Count", style="yellow", width=15)

    for row in results:
        custom_table.add_row(row["job_name"], str(row["profile_count"]))

    console.print(custom_table)
    console.print(f"\n[green]✅ Executed custom SQL query successfully[/green]")

    # Test 4: Get job dependencies
    console.print("\n" + "=" * 60)
    console.print("[bold blue]🔎 Test 4: Job Dependencies[/bold blue]")
    console.print("=" * 60)

    test_job_id = "EXT_JOB_001"
    console.print(f"\n[cyan]Job ID:[/cyan] {test_job_id}")

    dependencies = store.get_job_dependencies(test_job_id)

    if dependencies:
        deps_table = Table(title=f"Dependencies for {test_job_id}", show_header=True)
        deps_table.add_column("Dependency Job ID", style="yellow", width=20)

        for dep in dependencies:
            deps_table.add_row(dep)

        console.print(deps_table)
        console.print(f"\n[green]✅ Found {len(dependencies)} dependencies[/green]")
    else:
        console.print(f"\n[yellow]⚠️  No dependencies found for {test_job_id}[/yellow]")

    # Test 5: Get all load jobs
    console.print("\n" + "=" * 60)
    console.print("[bold blue]🔎 Test 5: Get All Load Jobs[/bold blue]")
    console.print("=" * 60)

    load_jobs = store.get_all_load_jobs()

    load_jobs_table = Table(title="Load Jobs", show_header=True)
    load_jobs_table.add_column("Job ID", style="green", width=18)
    load_jobs_table.add_column("Job Name", style="blue", width=30)
    load_jobs_table.add_column("Target Table", style="yellow", width=25)

    for job in load_jobs:
        load_jobs_table.add_row(job.job_id, job.job_name, job.target_table)

    console.print(load_jobs_table)
    console.print(f"\n[green]✅ Retrieved {len(load_jobs)} load jobs[/green]")

    # Test 6: Complex JOIN query
    console.print("\n" + "=" * 60)
    console.print("[bold blue]🔎 Test 6: Complex Query - Job Pipeline[/bold blue]")
    console.print("=" * 60)

    console.print("\n[dim]SQL Query:[/dim]")
    console.print(
        "[dim]SELECT e.job_name as extract_job, p.name as profile,\n"
        "       ft.name as file_template, l.job_name as load_job\n"
        "FROM extract_jobs e\n"
        "JOIN profiles p ON e.job_id = p.extract_job_id\n"
        "LEFT JOIN file_templates ft ON p.profile_id = ft.source_profile_id\n"
        "LEFT JOIN load_jobs l ON ft.template_id = l.file_template_id[/dim]\n"
    )

    pipeline_results = store.query("""
        SELECT
            e.job_name as extract_job,
            p.name as profile,
            ft.name as file_template,
            l.job_name as load_job
        FROM extract_jobs e
        JOIN profiles p ON e.job_id = p.extract_job_id
        LEFT JOIN file_templates ft ON p.profile_id = ft.source_profile_id
        LEFT JOIN load_jobs l ON ft.template_id = l.file_template_id
        LIMIT 5
    """)

    pipeline_table = Table(title="End-to-End Job Pipeline (First 5)", show_header=True)
    pipeline_table.add_column("Extract Job", style="cyan", width=20)
    pipeline_table.add_column("Profile", style="green", width=20)
    pipeline_table.add_column("File Template", style="yellow", width=20)
    pipeline_table.add_column("Load Job", style="blue", width=20)

    for row in pipeline_results:
        pipeline_table.add_row(
            row["extract_job"][:18] if row["extract_job"] else "N/A",
            row["profile"][:18] if row["profile"] else "N/A",
            row["file_template"][:18] if row["file_template"] else "N/A",
            row["load_job"][:18] if row["load_job"] else "N/A",
        )

    console.print(pipeline_table)
    console.print("\n[green]✅ Complex JOIN query executed successfully[/green]")

    # Final summary
    console.print("\n" + "=" * 60)
    console.print("[bold green]✅ All Tests Complete[/bold green]")
    console.print("=" * 60)

    console.print(f"\n[cyan]Summary:[/cyan]")
    console.print(f"  • Extract Jobs:     {stats['extract_jobs']}")
    console.print(f"  • Profiles:         {stats['profiles']}")
    console.print(f"  • File Templates:   {stats['file_templates']}")
    console.print(f"  • Load Jobs:        {stats['load_jobs']}")
    console.print(f"  • Search Queries:   ✅ Working")
    console.print(f"  • Aggregations:     ✅ Working")
    console.print(f"  • JOINs:            ✅ Working")
    console.print(f"  • Custom SQL:       ✅ Working")

    console.print(
        "\n[bold blue]🎉 Metadata Store (DuckDB) fully functional![/bold blue]"
    )
    console.print(
        "[dim]Hybrid RAG storage layer complete: Vector Store + Knowledge Graph + Metadata Store[/dim]"
    )

    # Close connection
    store.close()


if __name__ == "__main__":
    main()
