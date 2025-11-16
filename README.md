# Metadata Intelligence System

**AI-powered metadata extraction and knowledge graph generation for data engineering organizations**

## Overview

This system automatically analyzes SQL queries, extracts semantic meaning, builds knowledge graphs, and generates documentation - eliminating manual tribal knowledge capture.

### The Problem We're Solving

- **1000+ SQL files** scattered across ETL tools, each 1000+ lines
- **Tribal knowledge** locked in business analysts' heads
- **No centralized lineage** or business rule documentation
- **Manual documentation** is time-consuming and becomes outdated

### What This System Does

1. **Extracts metadata** from SQL queries (tables, columns, joins, aggregations)
2. **Builds lineage** showing how data flows through transformations
3. **Generates knowledge nodes** (auto-documentation like your BAs create manually)
4. **Enables natural language queries** about data relationships
5. **Identifies gaps** and asks analysts to fill in missing context

---

## Quick Start

### 1. Activate Virtual Environment

```bash
cd /home/amityada/metadata-intelligence
source venv/bin/activate
```

### 2. Run the Demo

```bash
python test_parser.py
```

This will:
- Parse 2 sample SQL files
- Extract tables, columns, joins, aggregations, filters
- Display beautiful formatted output

### 3. Try It Yourself

```python
from src.parsers.sql_parser import SQLParser

# Create parser
parser = SQLParser(dialect="postgres")

# Parse your SQL
sql = """
SELECT
    c.customer_id,
    SUM(o.order_amount) as total_revenue
FROM customers c
JOIN orders o ON c.customer_id = o.customer_id
GROUP BY c.customer_id
"""

# Extract metadata
analysis = parser.analyze_query(sql)

print(f"Tables: {[t.name for t in analysis['tables']]}")
print(f"Joins: {analysis['joins']}")
print(f"Aggregations: {analysis['aggregations']}")
```

---

## Project Structure

```
metadata-intelligence/
├── src/
│   ├── domain/              # Core domain models
│   │   ├── __init__.py
│   │   └── entities.py      # Table, Column, Transform, KnowledgeNode, etc.
│   ├── parsers/             # SQL parsing logic
│   │   ├── __init__.py
│   │   └── sql_parser.py    # SQLParser using sqlglot
│   ├── analyzers/           # Semantic analysis (TODO)
│   ├── graph/               # Graph storage (TODO)
│   ├── agents/              # AI agents for knowledge generation (TODO)
│   └── ui/                  # Streamlit interface (TODO)
├── tests/                   # Unit tests
├── data/
│   └── sample_sql/          # Sample SQL files for testing
├── venv/                    # Python virtual environment
├── requirements.txt         # Python dependencies
├── test_parser.py           # Demo script
└── README.md               # This file
```

---

## Core Domain Models

### Table
Represents a database table with columns, schema, metadata

### Column
Individual column with data type, nullability, relationships

### Transform
Data transformation operations (SELECT, JOIN, AGGREGATE, etc.)

### BusinessRule
Captures semantic meaning and business logic

### KnowledgeNode
Auto-generated documentation node (like your BA's XML nodes)

### Lineage
Column-level lineage showing data flow

---

## Technology Stack

| Component | Technology | Purpose |
|-----------|-----------|---------|
| **SQL Parsing** | sqlglot | Robust SQL parser supporting 20+ dialects |
| **Graph Storage** | NetworkX (local) → Neptune (AWS) | Store and query relationships |
| **AI/LLM** | Claude API (Anthropic) | Semantic analysis, knowledge generation |
| **UI** | Streamlit | Simple, fast web interface |
| **Data Models** | Pydantic | Type-safe domain models |
| **Testing** | pytest | Unit and integration tests |
| **Logging** | loguru | Better logging with color |

---

## What We've Built So Far ✅

- [x] Python 3.12 virtual environment
- [x] All core dependencies installed
- [x] Domain models (Table, Column, Transform, KnowledgeNode, etc.)
- [x] SQL parser with sqlglot
- [x] Extract tables, columns, joins, aggregations, filters
- [x] Sample SQL files
- [x] Test script with beautiful output

## Next Steps 🚀

### Phase 1: Graph Storage
- [ ] Build NetworkX graph builder
- [ ] Store tables, columns, lineage as graph
- [ ] Query graph for lineage paths
- [ ] Visualize graph with matplotlib

### Phase 2: AI Analysis
- [ ] Integrate Claude API
- [ ] Semantic analysis of SQL logic
- [ ] Pattern detection (business rules)
- [ ] Auto-generate knowledge nodes
- [ ] Confidence scoring

### Phase 3: Streamlit UI
- [ ] File upload interface
- [ ] Visual lineage diagram
- [ ] Knowledge node viewer
- [ ] Natural language query interface
- [ ] Approve/reject AI suggestions

### Phase 4: Production Ready
- [ ] Migrate to AWS Neptune (graph DB)
- [ ] Use AWS Bedrock (managed Claude)
- [ ] S3 for SQL file storage
- [ ] Lambda for batch processing
- [ ] Make AL2 compatible

---

## Example Output

```
🗄️  Extracted Tables
┌──────────┬────────┬────────────┬──────────────────────┐
│ Database │ Schema │ Table Name │ Fully Qualified Name │
├──────────┼────────┼────────────┼──────────────────────┤
│ N/A      │ raw    │ customers  │ raw.customers        │
│ N/A      │ raw    │ orders     │ raw.orders           │
└──────────┴────────┴────────────┴──────────────────────┘

🎯 SELECT Columns
┌──────────────┬──────────────┬────────────────────┐
│ Column Name  │ Alias        │ Expression         │
├──────────────┼──────────────┼────────────────────┤
│ customer_id  │ N/A          │ c.customer_id      │
│ total_revenue│ total_revenue│ SUM(o.order_amount)│
└──────────────┴──────────────┴────────────────────┘
```

---

## Development

### Run Tests
```bash
pytest tests/
```

### Format Code
```bash
black src/
```

### Type Check
```bash
mypy src/
```

### Lint
```bash
ruff check src/
```

---

## Architecture Principles

1. **Production-ready from day 1** - Write clean, tested code
2. **Step-by-step iteration** - Build incrementally, validate often
3. **Local first, cloud later** - Prototype on laptop, deploy to AWS
4. **AI-assisted, human-verified** - Generate docs automatically, let analysts review
5. **AL2 compatible** - Code runs on both Ubuntu and Amazon Linux 2

---

## Questions?

This is your metadata intelligence system. We're building it step by step, with you in control.

**Current Status:** ✅ Phase 0 Complete - SQL Parser Working

**Next Up:** Build graph storage to capture relationships

Ready to continue? Just ask!
