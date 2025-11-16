#!/usr/bin/env python3
"""Test script for SQL Vector Store semantic similarity search.

This script:
1. Loads all 10 RCA SQL profiles
2. Adds them to ChromaDB vector store with OpenAI embeddings
3. Tests semantic similarity search
4. Validates that RCA family is detected (high similarity scores)

Usage:
    # Set your OpenAI API key in .env file first
    python test_vector_store.py
"""

import json
import sys
from pathlib import Path

from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from src.domain.datanet import Profile
from src.rag.vector_store import SQLVectorStore

console = Console()


def main():
    """Main test function."""
    # Load environment variables
    load_dotenv()

    console.print(
        Panel.fit(
            "[bold cyan]🔍 Vector Store Test - SQL Semantic Similarity[/bold cyan]\n"
            "[dim]Testing ChromaDB + OpenAI embeddings for RCA family detection[/dim]",
            border_style="cyan",
        )
    )

    # Initialize vector store
    console.print("\n[yellow]📦 Initializing vector store...[/yellow]")
    try:
        vector_store = SQLVectorStore()
        console.print("[green]✅ Vector store initialized[/green]")
    except Exception as e:
        console.print(f"[red]❌ Failed to initialize vector store: {e}[/red]")
        console.print(
            "\n[yellow]💡 Hint: Make sure OPENAI_API_KEY is set in .env file[/yellow]"
        )
        return

    # Clear existing data for clean test
    console.print("[yellow]🧹 Clearing existing data...[/yellow]")
    vector_store.clear()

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

    for profile in profiles:
        profile_table.add_row(
            profile.profile_id, profile.name, str(profile.sql_line_count)
        )

    console.print(profile_table)

    # Add all profiles to vector store
    console.print("\n[yellow]💾 Adding profiles to vector store (generating embeddings)...[/yellow]")
    console.print("[dim]This will call OpenAI API - may take 10-20 seconds[/dim]")

    try:
        for i, profile in enumerate(profiles, 1):
            console.print(f"  [{i}/{len(profiles)}] Embedding: {profile.name}")
            vector_store.add_profile(profile)
            console.print(f"  [green]✅ Added: {profile.name}[/green]")

        console.print(
            f"\n[green]✅ All profiles added. Vector store has {vector_store.count()} items[/green]"
        )
    except Exception as e:
        console.print(f"\n[red]❌ Error adding profiles: {e}[/red]")
        console.print(
            "\n[yellow]💡 Check that your OPENAI_API_KEY is valid and has credits[/yellow]"
        )
        return

    # Test: Find similar SQLs to the first profile
    console.print("\n" + "=" * 60)
    console.print("[bold blue]🔎 Testing Similarity Search[/bold blue]")
    console.print("=" * 60)

    test_profile = profiles[0]
    console.print(f"\n[cyan]Query Profile:[/cyan] {test_profile.name}")
    console.print(f"[dim]Profile ID: {test_profile.profile_id}[/dim]")

    try:
        similar = vector_store.find_similar_to_profile(test_profile.profile_id, top_k=10)

        # Display results
        result_table = Table(title="🎯 Top 10 Similar SQL Profiles (by Semantic Similarity)")
        result_table.add_column("Rank", style="cyan", width=6)
        result_table.add_column("Profile Name", style="green", width=35)
        result_table.add_column("Similarity", style="yellow", width=12)
        result_table.add_column("Output Table", style="blue", width=30)

        for i, (profile, score) in enumerate(similar, 1):
            # Color code similarity score
            if score > 0.95:
                score_str = f"[bold green]{score:.4f}[/bold green]"
            elif score > 0.7:
                score_str = f"[green]{score:.4f}[/green]"
            elif score > 0.5:
                score_str = f"[yellow]{score:.4f}[/yellow]"
            else:
                score_str = f"[red]{score:.4f}[/red]"

            result_table.add_row(
                str(i),
                profile.name,
                score_str,
                profile.output_tables[0] if profile.output_tables else "N/A",
            )

        console.print(result_table)

        # Analysis
        console.print("\n" + "=" * 60)
        console.print("[bold blue]📊 Analysis[/bold blue]")
        console.print("=" * 60)

        # Exclude the query profile itself (first result)
        other_profiles = similar[1:]

        if other_profiles:
            avg_similarity = sum(score for _, score in other_profiles) / len(
                other_profiles
            )
            min_similarity = min(score for _, score in other_profiles)
            max_similarity = max(score for _, score in other_profiles)

            console.print(f"\n[cyan]Statistics (excluding query profile):[/cyan]")
            console.print(f"  Average Similarity: [yellow]{avg_similarity:.4f}[/yellow]")
            console.print(f"  Min Similarity:     [yellow]{min_similarity:.4f}[/yellow]")
            console.print(f"  Max Similarity:     [yellow]{max_similarity:.4f}[/yellow]")

            # Success criteria
            console.print(f"\n[cyan]Success Criteria:[/cyan]")
            console.print(
                "  [dim]RCA family should have average similarity > 0.70[/dim]"
            )

            if avg_similarity > 0.70:
                console.print(
                    "\n[bold green]✅ SUCCESS: RCA family detected![/bold green]"
                )
                console.print(
                    "[green]All profiles are semantically similar, implementing the same pattern.[/green]"
                )
            elif avg_similarity > 0.50:
                console.print(
                    "\n[bold yellow]⚠️  PARTIAL: Moderate similarity detected[/bold yellow]"
                )
                console.print(
                    "[yellow]Profiles show some similarity but may need refinement.[/yellow]"
                )
            else:
                console.print(
                    "\n[bold red]❌ FAIL: Low similarity scores[/bold red]"
                )
                console.print(
                    "[red]Profiles may not implement the same pattern, or embeddings need tuning.[/red]"
                )

            # Interpretation guide
            console.print(f"\n[cyan]Similarity Score Interpretation:[/cyan]")
            console.print("  [green]0.95-1.00:[/green] Nearly identical SQL")
            console.print("  [green]0.70-0.95:[/green] Same pattern, different details")
            console.print("  [yellow]0.50-0.70:[/yellow] Related but different patterns")
            console.print("  [red]0.00-0.50:[/red] Completely different logic")

    except Exception as e:
        console.print(f"\n[red]❌ Error during similarity search: {e}[/red]")
        return

    # Final summary
    console.print("\n" + "=" * 60)
    console.print("[bold green]✅ Test Complete[/bold green]")
    console.print("=" * 60)
    console.print(
        f"\n[cyan]Vector store successfully tested with {len(profiles)} SQL profiles[/cyan]"
    )
    console.print(
        "[dim]Next step: Build Pattern Detector Agent to automatically cluster these profiles[/dim]"
    )


if __name__ == "__main__":
    main()
