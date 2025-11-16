#!/usr/bin/env python3
"""Test script for Concept Generator Agent.

This script:
1. Loads SQL profiles
2. Populates Vector Store and Knowledge Graph
3. Runs Pattern Detector to get clusters
4. Uses Claude Sonnet 4.5 to generate concept node
5. Displays the generated documentation and gaps

Usage:
    python test_concept_generator.py
"""

import json
import sys
from pathlib import Path

from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel
from rich.syntax import Syntax
from rich.table import Table

# Load environment variables
load_dotenv()

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from src.agents.concept_generator_agent import ConceptGeneratorAgent
from src.agents.pattern_detector_agent import PatternDetectorAgent
from src.domain.datanet import Profile
from src.graph.metadata_graph import MetadataGraph
from src.rag.vector_store import SQLVectorStore

console = Console()


def main():
    """Main test function."""
    console.print(
        Panel.fit(
            "[bold blue]🤖 Concept Generator Agent Test - Claude Sonnet 4.5[/bold blue]\n"
            "[dim]Auto-generating BA-quality documentation from SQL patterns[/dim]",
            border_style="blue",
        )
    )

    # Load profiles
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

    console.print(f"[green]✅ Loaded {len(profiles)} profiles[/green]\n")

    # Initialize storage layers
    console.print("[yellow]📦 Initializing storage layers...[/yellow]")
    vector_store = SQLVectorStore()
    knowledge_graph = MetadataGraph()

    # Populate storage
    console.print("[dim]  Populating Vector Store and Knowledge Graph...[/dim]")
    for profile in profiles:
        vector_store.add_profile(profile)
        knowledge_graph.add_profile(profile, parse_sql=True)

    console.print("[green]✅ Storage layers ready[/green]\n")

    # Detect clusters
    console.print("[yellow]🔍 Running Pattern Detector...[/yellow]")
    pattern_detector = PatternDetectorAgent(
        vector_store=vector_store,
        knowledge_graph=knowledge_graph,
        similarity_threshold=0.63,
        semantic_weight=0.85,
        structural_weight=0.15,
    )

    clusters = pattern_detector.detect_clusters(profiles)
    console.print(f"[green]✅ Detected {len(clusters)} cluster(s)[/green]\n")

    if not clusters:
        console.print("[red]❌ No clusters detected - cannot generate concept node[/red]")
        return

    # Take first cluster
    cluster = clusters[0]
    console.print(f"[bold cyan]📊 Selected cluster: {cluster.cluster_name}[/bold cyan]")
    console.print(f"   • Profiles: {len(cluster.profile_ids)}")
    console.print(f"   • Similarity: {cluster.similarity_score:.3f}")
    console.print(f"   • Common Logic: {cluster.common_logic}\n")

    # Initialize Concept Generator
    console.print("[yellow]🤖 Initializing Concept Generator Agent...[/yellow]")
    try:
        generator = ConceptGeneratorAgent()
        console.print("[green]✅ Agent ready[/green]\n")
    except ValueError as e:
        console.print(f"[red]❌ {e}[/red]")
        return

    # Generate concept node
    console.print(
        Panel(
            "[bold yellow]🎨 Generating concept node with Claude Sonnet 4.5...[/bold yellow]\n"
            "[dim]This may take 10-30 seconds as Claude analyzes the SQL patterns[/dim]",
            border_style="yellow",
        )
    )

    concept_node = generator.generate_concept_node(cluster, profiles)

    console.print("\n[bold green]✅ Concept node generated![/bold green]\n")

    # Display results
    console.print("=" * 60)
    console.print("[bold blue]📄 Generated Concept Node Summary[/bold blue]")
    console.print("=" * 60)

    summary_table = Table(show_header=False, box=None)
    summary_table.add_column("Label", style="cyan", width=20)
    summary_table.add_column("Value", style="yellow")

    summary_table.add_row("Concept ID", concept_node.concept_id)
    summary_table.add_row("Concept Name", concept_node.concept_name)
    summary_table.add_row(
        "Confidence Score", f"{concept_node.confidence_score:.0%}"
    )
    summary_table.add_row("Source Profiles", str(len(concept_node.source_profile_ids)))
    summary_table.add_row("Business Rules", str(len(concept_node.rules)))
    summary_table.add_row("Gaps Identified", str(len(concept_node.gaps)))

    console.print(summary_table)

    # Show context
    console.print("\n" + "=" * 60)
    console.print("[bold blue]📖 Context (What/Why)[/bold blue]")
    console.print("=" * 60)
    console.print(Panel(concept_node.context, border_style="cyan"))

    # Show instructions preview
    if concept_node.instructions:
        console.print("\n" + "=" * 60)
        console.print("[bold blue]📝 Instructions (How-To) - Preview[/bold blue]")
        console.print("=" * 60)
        instructions_preview = (
            concept_node.instructions[:500] + "..."
            if len(concept_node.instructions) > 500
            else concept_node.instructions
        )
        console.print(Panel(instructions_preview, border_style="green"))

    # Show business rules
    if concept_node.rules:
        console.print("\n" + "=" * 60)
        console.print("[bold blue]⚖️  Business Rules[/bold blue]")
        console.print("=" * 60)
        for i, rule in enumerate(concept_node.rules, 1):
            console.print(f"  {i}. {rule}")

    # Show gaps
    console.print("\n" + "=" * 60)
    console.print("[bold yellow]🚧 Gaps Needing BA Review[/bold yellow]")
    console.print("=" * 60)

    if concept_node.gaps:
        for i, gap in enumerate(concept_node.gaps, 1):
            console.print(f"  [yellow]{i}.[/yellow] {gap}")
    else:
        console.print("  [green]No gaps identified - high confidence generation[/green]")

    # Save XML
    output_dir = Path("data/output")
    output_dir.mkdir(exist_ok=True)

    xml_file = output_dir / f"{concept_node.concept_name}.xml"
    with open(xml_file, "w") as f:
        f.write(concept_node.metadata.get("generated_xml", ""))

    console.print(f"\n[bold cyan]💾 Saved XML to: {xml_file}[/bold cyan]")

    # Show XML preview
    console.print("\n" + "=" * 60)
    console.print("[bold blue]📋 Generated XML (Preview)[/bold blue]")
    console.print("=" * 60)

    generated_xml = concept_node.metadata.get("generated_xml", "")
    xml_preview = (
        generated_xml[:800] + "\n\n... (truncated, see full XML in file)"
        if len(generated_xml) > 800
        else generated_xml
    )
    syntax = Syntax(xml_preview, "xml", theme="monokai", line_numbers=True)
    console.print(syntax)

    # Final summary
    console.print("\n" + "=" * 60)
    console.print("[bold green]✅ Concept Generation Complete![/bold green]")
    console.print("=" * 60)

    console.print(
        f"\n[bold cyan]📌 Generated BA-quality documentation for {cluster.cluster_name}[/bold cyan]"
    )
    console.print(
        f"[bold cyan]📌 Identified {len(concept_node.gaps)} gaps for human review[/bold cyan]"
    )
    console.print(
        f"[bold cyan]📌 Confidence: {concept_node.confidence_score:.0%}[/bold cyan]"
    )
    console.print(
        f"[bold cyan]📌 Output saved to: {xml_file.name}[/bold cyan]"
    )

    console.print(
        "\n[dim]This concept node can now be reviewed by BAs, refined, and added to the knowledge base.[/dim]"
    )


if __name__ == "__main__":
    main()
