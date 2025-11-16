#!/usr/bin/env python3
"""Test script to validate SQL parser functionality.

This script demonstrates:
1. Loading SQL files
2. Parsing with SQLParser
3. Extracting metadata (tables, columns, joins, aggregations)
4. Pretty-printing results
"""

import sys
from pathlib import Path

from rich.console import Console
from rich.table import Table as RichTable
from rich.panel import Panel
from rich.syntax import Syntax

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from src.parsers.sql_parser import SQLParser

console = Console()


def load_sql_file(filepath: Path) -> str:
    """Load SQL from file."""
    with open(filepath) as f:
        return f.read()


def display_sql(sql: str, filename: str):
    """Display SQL with syntax highlighting."""
    console.print(Panel(
        Syntax(sql, "sql", theme="monokai", line_numbers=True),
        title=f"[bold cyan]📄 {filename}[/bold cyan]",
        border_style="cyan"
    ))


def display_tables(tables):
    """Display extracted tables in a nice table format."""
    if not tables:
        console.print("[yellow]No tables found[/yellow]")
        return

    table = RichTable(title="🗄️  Extracted Tables", show_header=True, header_style="bold magenta")
    table.add_column("Database", style="dim")
    table.add_column("Schema", style="dim")
    table.add_column("Table Name", style="cyan")
    table.add_column("Fully Qualified Name", style="green")

    for t in tables:
        table.add_row(
            t.database or "N/A",
            t.schema or "N/A",
            t.name,
            t.fully_qualified_name
        )

    console.print(table)


def display_columns(columns):
    """Display extracted columns."""
    if not columns:
        console.print("[yellow]No columns found[/yellow]")
        return

    table = RichTable(title="📊 Extracted Columns", show_header=True, header_style="bold magenta")
    table.add_column("Table", style="cyan")
    table.add_column("Column", style="green")
    table.add_column("Fully Qualified", style="dim")

    for col in columns[:20]:  # Show first 20
        table.add_row(col.table_name, col.name, col.fully_qualified_name)

    if len(columns) > 20:
        console.print(f"[dim]... and {len(columns) - 20} more columns[/dim]")

    console.print(table)


def display_select_columns(select_cols):
    """Display SELECT columns with expressions."""
    if not select_cols:
        console.print("[yellow]No SELECT columns found[/yellow]")
        return

    table = RichTable(title="🎯 SELECT Columns", show_header=True, header_style="bold magenta")
    table.add_column("Column Name", style="cyan")
    table.add_column("Alias", style="green")
    table.add_column("Expression", style="yellow")

    for col in select_cols:
        table.add_row(
            col.get("name", "N/A"),
            col.get("alias") or "N/A",
            col.get("expression", "")[:60] + ("..." if len(col.get("expression", "")) > 60 else "")
        )

    console.print(table)


def display_joins(joins):
    """Display JOIN operations."""
    if not joins:
        console.print("[yellow]No JOINs found[/yellow]")
        return

    table = RichTable(title="🔗 JOIN Operations", show_header=True, header_style="bold magenta")
    table.add_column("Join Type", style="cyan")
    table.add_column("Right Table", style="green")
    table.add_column("Condition", style="yellow")

    for join in joins:
        table.add_row(
            join.get("type", "INNER"),
            join.get("right_table", "N/A"),
            join.get("condition", "N/A")
        )

    console.print(table)


def display_aggregations(aggregations):
    """Display aggregation functions."""
    if not aggregations:
        console.print("[yellow]No aggregations found[/yellow]")
        return

    table = RichTable(title="📈 Aggregations", show_header=True, header_style="bold magenta")
    table.add_column("Function", style="cyan")
    table.add_column("Expression", style="yellow")

    for agg in aggregations:
        table.add_row(
            agg.get("function", "N/A"),
            agg.get("expression", "N/A")
        )

    console.print(table)


def display_filters(filters):
    """Display WHERE filters."""
    if not filters:
        console.print("[yellow]No WHERE filters found[/yellow]")
        return

    console.print(Panel(
        "\n".join([f"• {f}" for f in filters]),
        title="🔍 WHERE Filters",
        border_style="yellow"
    ))


def analyze_sql_file(filepath: Path):
    """Analyze a single SQL file and display results."""
    console.rule(f"[bold blue]Analyzing: {filepath.name}[/bold blue]", style="blue")
    console.print()

    # Load SQL
    sql = load_sql_file(filepath)
    display_sql(sql, filepath.name)
    console.print()

    # Parse and analyze
    parser = SQLParser(dialect="postgres")
    analysis = parser.analyze_query(sql)

    # Display results
    display_tables(analysis["tables"])
    console.print()

    display_select_columns(analysis["select_columns"])
    console.print()

    display_joins(analysis["joins"])
    console.print()

    display_aggregations(analysis["aggregations"])
    console.print()

    display_filters(analysis["filters"])
    console.print()

    # Display column count
    console.print(f"[bold green]✅ Total columns referenced: {len(analysis['columns'])}[/bold green]")
    console.print()


def main():
    """Main entry point."""
    console.print(Panel.fit(
        "[bold cyan]🔬 SQL Metadata Parser - Test Suite[/bold cyan]\n"
        "[dim]Extracting metadata from sample SQL files...[/dim]",
        border_style="cyan"
    ))
    console.print()

    # Find all SQL files
    sql_dir = Path(__file__).parent / "data" / "sample_sql"
    sql_files = list(sql_dir.glob("*.sql"))

    if not sql_files:
        console.print("[red]❌ No SQL files found in data/sample_sql/[/red]")
        return

    console.print(f"[green]Found {len(sql_files)} SQL file(s)[/green]")
    console.print()

    # Analyze each file
    for sql_file in sql_files:
        analyze_sql_file(sql_file)
        console.print()

    console.print(Panel.fit(
        "[bold green]✅ Analysis Complete![/bold green]\n"
        "[dim]Next steps: Build graph storage and AI analysis[/dim]",
        border_style="green"
    ))


if __name__ == "__main__":
    main()
