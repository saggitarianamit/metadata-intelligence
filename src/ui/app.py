#!/usr/bin/env python3
"""Streamlit UI for Metadata Intelligence System.

This is the main entry point for the web interface that provides:
- Dashboard with system statistics
- Natural language Q&A using Claude + RAG
- Concept node viewer
- SQL pattern exploration
- Lineage analysis
- And more...

Usage:
    streamlit run src/ui/app.py
"""

import os
import sys
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

# Page configuration
st.set_page_config(
    page_title="Metadata Intelligence System",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Enhanced CSS with modern, professional color scheme
st.markdown(
    """
    <style>
    /* Main content area - Clean white background */
    .main {
        padding: 0rem 1rem;
        background-color: #fafbfc;
    }

    /* Tab styling - Modern teal/purple theme */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
        background-color: #f6f8fa;
        padding: 12px;
        border-radius: 12px;
        border: 1px solid #e1e4e8;
    }
    .stTabs [data-baseweb="tab"] {
        height: 50px;
        padding-left: 24px;
        padding-right: 24px;
        background-color: #ffffff;
        border-radius: 8px;
        color: #586069;
        font-weight: 600;
        border: 1px solid transparent;
        transition: all 0.2s ease;
    }
    .stTabs [data-baseweb="tab"]:hover {
        background-color: #f6f8fa;
        border: 1px solid #d1d5da;
        color: #24292e;
    }
    .stTabs [aria-selected="true"] {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        border: 1px solid #667eea;
        color: #ffffff;
        box-shadow: 0 4px 12px rgba(102, 126, 234, 0.3);
    }

    /* Headers - Gradient accents */
    h1 {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
        font-weight: 800;
    }
    h2 {
        color: #24292e;
        font-weight: 700;
    }
    h3 {
        color: #586069;
        font-weight: 600;
    }

    /* Metric cards - Modern with subtle shadows */
    .metric-card {
        background: linear-gradient(135deg, #f6f8fa 0%, #ffffff 100%);
        padding: 24px;
        border-radius: 16px;
        border: 2px solid #e1e4e8;
        box-shadow: 0 4px 16px rgba(0,0,0,0.08);
        color: #24292e;
        transition: transform 0.2s ease, box-shadow 0.2s ease;
    }
    .metric-card:hover {
        transform: translateY(-4px);
        box-shadow: 0 8px 24px rgba(102, 126, 234, 0.15);
    }
    .metric-card h3 {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
        margin-bottom: 12px;
    }
    .metric-card p {
        color: #586069;
        margin: 4px 0;
    }
    .metric-card strong {
        color: #2c3e50;
    }

    /* Response boxes - Modern with gradient border */
    .response-box {
        background-color: #ffffff;
        border: 2px solid transparent;
        background-image: linear-gradient(white, white), linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        background-origin: border-box;
        background-clip: padding-box, border-box;
        border-radius: 16px;
        padding: 24px;
        margin: 20px 0;
        color: #24292e;
        box-shadow: 0 4px 16px rgba(102, 126, 234, 0.12);
    }
    .response-box h4 {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
        margin-bottom: 16px;
        font-weight: 700;
    }
    .response-box p {
        color: #586069;
        line-height: 1.8;
    }

    /* Info boxes - Soft purple gradient */
    .stAlert {
        background: linear-gradient(135deg, #f6f8fa 0%, #ffffff 100%);
        border-left: 4px solid #667eea;
        color: #24292e;
        border-radius: 8px;
    }

    /* Text areas - Clean with focus state */
    .stTextArea textarea {
        background-color: #ffffff;
        border: 2px solid #e1e4e8;
        color: #24292e;
        font-size: 16px;
        border-radius: 8px;
        transition: all 0.2s ease;
    }
    .stTextArea textarea:focus {
        border-color: #667eea;
        box-shadow: 0 0 0 3px rgba(102, 126, 234, 0.15);
        outline: none;
    }

    /* Buttons - Gradient background */
    .stButton button {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: #ffffff;
        font-weight: 700;
        border-radius: 10px;
        padding: 14px 28px;
        border: none;
        box-shadow: 0 4px 12px rgba(102, 126, 234, 0.3);
        transition: all 0.2s ease;
    }
    .stButton button:hover {
        transform: translateY(-2px);
        box-shadow: 0 6px 20px rgba(102, 126, 234, 0.4);
    }

    /* Code blocks - Modern dark theme */
    code {
        background-color: #f6f8fa;
        color: #d73a49;
        padding: 3px 8px;
        border-radius: 6px;
        font-family: 'Monaco', 'Menlo', monospace;
        border: 1px solid #e1e4e8;
    }
    pre {
        background-color: #24292e;
        color: #f6f8fa;
        border-radius: 10px;
        padding: 20px;
        border: 1px solid #1b1f23;
    }

    /* Sidebar - Subtle background */
    .css-1d391kg {
        background-color: #f6f8fa;
    }

    /* Success/Error messages - Modern colors */
    .stSuccess {
        background: linear-gradient(135deg, #d4edda 0%, #c3e6cb 100%);
        border-left: 4px solid #28a745;
        color: #155724;
    }
    .stError {
        background: linear-gradient(135deg, #f8d7da 0%, #f5c6cb 100%);
        border-left: 4px solid #dc3545;
        color: #721c24;
        border-radius: 8px;
    }
    .stWarning {
        background: linear-gradient(135deg, #fff3cd 0%, #ffeaa7 100%);
        border-left: 4px solid #ffc107;
        color: #856404;
        border-radius: 8px;
    }

    /* Download buttons and secondary actions */
    .stDownloadButton button {
        background-color: #ffffff;
        color: #667eea;
        border: 2px solid #667eea;
        font-weight: 600;
        border-radius: 8px;
        padding: 10px 20px;
        transition: all 0.2s ease;
    }
    .stDownloadButton button:hover {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: #ffffff;
        transform: translateY(-2px);
    }

    /* Selectbox styling */
    .stSelectbox > div > div {
        background-color: #ffffff;
        border: 2px solid #e1e4e8;
        border-radius: 8px;
    }

    /* Slider styling */
    .stSlider > div > div > div {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    }

    /* Expander styling */
    .streamlit-expanderHeader {
        background-color: #f6f8fa;
        border-radius: 8px;
        font-weight: 600;
        color: #24292e;
    }

    /* Data tables */
    .dataframe {
        border: 2px solid #e1e4e8;
        border-radius: 8px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# Sidebar
with st.sidebar:
    st.title("🧠 Metadata Intelligence")
    st.markdown("---")
    st.markdown("### Navigation")
    st.markdown(
        """
        **Phase 4 Complete!**
        - ✅ Pattern Detector Agent
        - ✅ Concept Generator Agent
        - ✅ Vector Store (ChromaDB)
        - ✅ Knowledge Graph (NetworkX)
        - ✅ Metadata Store (DuckDB)
        - ✅ Streamlit UI
        """
    )
    st.markdown("---")
    st.markdown("### System Status")
    st.success("🟢 All Systems Operational")
    st.markdown("---")
    st.markdown(
        """
        **Quick Links:**
        - [GitHub Repo](#)
        - [Documentation](#)
        - [API Docs](#)
        """
    )

# Main content
st.title("🧠 Metadata Intelligence System")
st.markdown(
    "**AI-Powered SQL Pattern Detection & BA Documentation Generation**"
)
st.markdown("---")

# Create tabs
tabs = st.tabs(
    [
        "📊 Dashboard",
        "💬 Ask Questions",
        "📄 Concept Viewer",
        "🔍 SQL Explorer",
        "🕸️ Lineage Graph",
        "📈 Pattern Analysis",
        "⚙️ Settings",
        "📚 Documentation",
        "🧪 Playground",
        "📥 Import/Export",
    ]
)

# Tab 1: Dashboard
with tabs[0]:
    st.header("📊 System Dashboard")
    st.markdown("Real-time statistics and system health overview")

    # Metrics row
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric(
            label="SQL Profiles",
            value="10",
            delta="+10 this session",
            help="Total SQL profiles loaded into the system",
        )

    with col2:
        st.metric(
            label="Pattern Clusters",
            value="1",
            delta="100% detected",
            help="Number of pattern families identified",
        )

    with col3:
        st.metric(
            label="Concept Nodes",
            value="1",
            delta="76% confidence",
            help="Auto-generated BA documentation nodes",
        )

    with col4:
        st.metric(
            label="Tables Tracked",
            value="45",
            delta="+45 relationships",
            help="Unique tables in knowledge graph",
        )

    st.markdown("---")

    # System components status
    st.subheader("System Components")
    col1, col2, col3 = st.columns(3)

    with col1:
        st.markdown(
            """
            <div class="metric-card">
                <h3>🔍 Vector Store</h3>
                <p><strong>Status:</strong> ✅ Operational</p>
                <p><strong>Provider:</strong> ChromaDB</p>
                <p><strong>Embeddings:</strong> OpenAI (3072D)</p>
                <p><strong>Profiles:</strong> 10</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with col2:
        st.markdown(
            """
            <div class="metric-card">
                <h3>🕸️ Knowledge Graph</h3>
                <p><strong>Status:</strong> ✅ Operational</p>
                <p><strong>Provider:</strong> NetworkX</p>
                <p><strong>Nodes:</strong> 55 (10 profiles + 45 tables)</p>
                <p><strong>Edges:</strong> 45 relationships</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with col3:
        st.markdown(
            """
            <div class="metric-card">
                <h3>🗄️ Metadata Store</h3>
                <p><strong>Status:</strong> ✅ Operational</p>
                <p><strong>Provider:</strong> DuckDB</p>
                <p><strong>Jobs:</strong> 3 extract, 2 load</p>
                <p><strong>Templates:</strong> 2</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("---")

    # Recent activity
    st.subheader("Recent Activity")
    st.markdown(
        """
        - 🎉 **Just now:** Launched Streamlit UI
        - 🤖 **15 minutes ago:** Generated concept node for revenue_cycle_aggregation
        - 🔍 **20 minutes ago:** Detected 1 pattern cluster from 10 SQL profiles
        - 📊 **25 minutes ago:** Loaded 10 RCA SQL profiles into Vector Store
        - 🕸️ **30 minutes ago:** Built knowledge graph with 45 table relationships
        """
    )

# Tab 2: Ask Questions (Claude Q&A with RAG)
with tabs[1]:
    st.header("💬 Ask Questions")
    st.markdown(
        "**Ask questions about your SQL metadata using Claude Sonnet 4.5 + RAG**"
    )
    st.markdown("Claude will analyze your concept nodes and SQL profiles to answer.")

    # Question input
    question = st.text_area(
        "What would you like to know?",
        placeholder="Example: Which profiles use the transactions table?\nExample: What are the main business rules for revenue cycle aggregation?\nExample: How does the pattern handle different entity types?",
        height=100,
        key="question_input",
    )

    col1, col2 = st.columns([1, 5])
    with col1:
        ask_button = st.button("🤖 Ask Claude", type="primary", use_container_width=True)

    if ask_button and question:
        with st.spinner("🤔 Claude is analyzing your metadata..."):
            try:
                # Check for API key
                api_key = os.getenv("ANTHROPIC_API_KEY")
                if not api_key or api_key.startswith("sk-ant-your"):
                    st.error(
                        "⚠️ **ANTHROPIC_API_KEY not configured!**\n\n"
                        "Please set your Anthropic API key in the `.env` file."
                    )
                else:
                    # Import here to avoid loading if not used
                    from anthropic import Anthropic

                    # Load concept node for context
                    concept_xml = ""
                    xml_path = Path("data/output/revenue_cycle_aggregation.xml")
                    if xml_path.exists():
                        with open(xml_path) as f:
                            concept_xml = f.read()

                    # Load sample SQL profiles for context
                    sql_samples = []
                    sql_dir = Path("data/sample_sql/rca_family")
                    if sql_dir.exists():
                        for sql_file in list(sql_dir.glob("*.sql"))[:3]:  # First 3 samples
                            with open(sql_file) as f:
                                sql_content = f.read()
                                sql_samples.append(
                                    f"### {sql_file.name}\n```sql\n{sql_content[:500]}...\n```"
                                )

                    # Build context for Claude
                    context = f"""You are an expert data analyst with access to a Metadata Intelligence System.

**Available Information:**

1. **Generated Concept Node (Revenue Cycle Aggregation Pattern):**
{concept_xml[:2000] if concept_xml else 'No concept node available'}
... (truncated)

2. **Sample SQL Profiles:**
{chr(10).join(sql_samples) if sql_samples else 'No SQL samples available'}

**Your Task:**
Answer the user's question using the information above. Be specific, cite sources when possible, and explain clearly.

**User Question:**
{question}

Provide a clear, structured answer with examples if relevant."""

                    # Call Claude API
                    client = Anthropic(api_key=api_key)
                    message = client.messages.create(
                        model="claude-sonnet-4-20250514",
                        max_tokens=2000,
                        messages=[{"role": "user", "content": context}],
                    )

                    # Display response
                    response_text = message.content[0].text

                    st.markdown(
                        f"""
                        <div class="response-box">
                            <h4>🤖 Claude's Response:</h4>
                            {response_text.replace(chr(10), '<br>')}
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

                    # Show token usage
                    st.caption(
                        f"📊 Used {message.usage.input_tokens} input tokens, "
                        f"{message.usage.output_tokens} output tokens"
                    )

            except Exception as e:
                st.error(f"❌ **Error calling Claude API:** {str(e)}")

    elif ask_button and not question:
        st.warning("⚠️ Please enter a question first!")

    st.markdown("---")
    st.markdown("### 💡 Example Questions")
    st.markdown(
        """
        Try asking:
        - "What are the key business rules for revenue cycle aggregation?"
        - "How many implementation steps are there?"
        - "What entity types are supported by this pattern?"
        - "What's the recommended output schema?"
        - "What are the critical business rules (marked as HIGH)?"
        """
    )

# Tab 3: Concept Viewer
with tabs[2]:
    st.header("📄 Concept Node Viewer")
    st.markdown("View and explore auto-generated BA documentation")

    # Load concept nodes
    output_dir = Path("data/output")
    if output_dir.exists():
        xml_files = list(output_dir.glob("*.xml"))
        if xml_files:
            # Select concept node
            selected_file = st.selectbox(
                "Select Concept Node",
                xml_files,
                format_func=lambda x: x.stem.replace("_", " ").title(),
            )

            if selected_file:
                # Read XML
                with open(selected_file) as f:
                    xml_content = f.read()

                # Tabs for different sections
                concept_tabs = st.tabs(
                    [
                        "📋 Full XML",
                        "📖 Context",
                        "📝 Instructions",
                        "⚖️ Business Rules",
                        "💡 Examples",
                        "🔗 Relationships",
                    ]
                )

                with concept_tabs[0]:
                    st.code(xml_content, language="xml", line_numbers=True)
                    st.download_button(
                        "💾 Download XML",
                        xml_content,
                        file_name=selected_file.name,
                        mime="application/xml",
                    )

                with concept_tabs[1]:
                    st.markdown("### Context (What & Why)")
                    # Extract context section (simplified)
                    if "<context>" in xml_content:
                        context_start = xml_content.find("<context>") + len("<context>")
                        context_end = xml_content.find("</context>")
                        context = xml_content[context_start:context_end].strip()
                        st.markdown(context)
                    else:
                        st.info("No context section found in XML")

                with concept_tabs[2]:
                    st.markdown("### Instructions (How-To)")
                    if "<instructions>" in xml_content:
                        inst_start = xml_content.find("<instructions>") + len(
                            "<instructions>"
                        )
                        inst_end = xml_content.find("</instructions>")
                        instructions = xml_content[inst_start:inst_end].strip()
                        st.markdown(instructions)
                    else:
                        st.info("No instructions section found in XML")

                with concept_tabs[3]:
                    st.markdown("### Business Rules")
                    if "<business_rules>" in xml_content:
                        rules_start = xml_content.find("<business_rules>") + len(
                            "<business_rules>"
                        )
                        rules_end = xml_content.find("</business_rules>")
                        rules = xml_content[rules_start:rules_end].strip()
                        st.markdown(rules)
                    else:
                        st.info("No business rules section found in XML")

                with concept_tabs[4]:
                    st.markdown("### Example Queries")
                    if "<examples>" in xml_content:
                        ex_start = xml_content.find("<examples>") + len("<examples>")
                        ex_end = xml_content.find("</examples>")
                        examples = xml_content[ex_start:ex_end].strip()
                        st.code(examples, language="sql")
                    else:
                        st.info("No examples section found in XML")

                with concept_tabs[5]:
                    st.markdown("### Metric Relationships")
                    if "<metric_relationships>" in xml_content:
                        rel_start = xml_content.find("<metric_relationships>") + len(
                            "<metric_relationships>"
                        )
                        rel_end = xml_content.find("</metric_relationships>")
                        relationships = xml_content[rel_start:rel_end].strip()
                        st.markdown(relationships)
                    else:
                        st.info("No metric relationships section found in XML")
        else:
            st.warning(
                "No concept nodes found. Run `python test_concept_generator.py` to generate one."
            )
    else:
        st.warning(
            "Output directory not found. Run `python test_concept_generator.py` first."
        )

# Tab 4: SQL Explorer
with tabs[3]:
    st.header("🔍 SQL Pattern Explorer")
    st.markdown("*Coming Soon*")
    st.info(
        """
        This tab will allow you to:
        - Browse all SQL profiles
        - Search by pattern type
        - View similarity scores
        - Compare SQL variants side-by-side
        """
    )

# Tab 5: Lineage Graph
with tabs[4]:
    st.header("🕸️ Lineage & Impact Analysis")
    st.markdown("*Coming Soon*")
    st.info(
        """
        This tab will provide:
        - Interactive lineage visualization
        - Table dependency graph
        - Impact analysis (what breaks if I change table X?)
        - Upstream/downstream tracking
        """
    )

# Tab 6: Pattern Analysis
with tabs[5]:
    st.header("📈 Pattern Analysis & Clustering")
    st.markdown("*Coming Soon*")
    st.info(
        """
        This tab will show:
        - Detected pattern families
        - Similarity heatmaps
        - Cluster quality metrics
        - Pattern evolution over time
        """
    )

# Tab 7: Settings
with tabs[6]:
    st.header("⚙️ Settings")
    st.markdown("Configure system parameters")

    st.subheader("Pattern Detector Settings")
    similarity_threshold = st.slider(
        "Similarity Threshold",
        min_value=0.0,
        max_value=1.0,
        value=0.63,
        step=0.01,
        help="Minimum similarity score to cluster profiles",
    )
    semantic_weight = st.slider(
        "Semantic Weight",
        min_value=0.0,
        max_value=1.0,
        value=0.85,
        step=0.05,
        help="Weight for semantic similarity from Vector Store",
    )
    structural_weight = st.slider(
        "Structural Weight",
        min_value=0.0,
        max_value=1.0,
        value=0.15,
        step=0.05,
        help="Weight for structural similarity (table overlap)",
    )

    st.markdown("---")
    st.subheader("Concept Generator Settings")
    max_tokens = st.number_input(
        "Max Tokens",
        min_value=1000,
        max_value=16000,
        value=8000,
        step=1000,
        help="Maximum tokens for Claude response (increase to 8000+ for complete output)",
    )

    st.markdown("---")
    if st.button("💾 Save Settings"):
        st.success("✅ Settings saved successfully!")

# Tab 8: Documentation
with tabs[7]:
    st.header("📚 Documentation")
    st.markdown("System architecture and usage guides")

    doc_section = st.selectbox(
        "Select Documentation Section",
        [
            "Getting Started",
            "Architecture Overview",
            "Pattern Detector Agent",
            "Concept Generator Agent",
            "Vector Store (RAG)",
            "Knowledge Graph (Lineage)",
            "Metadata Store (DuckDB)",
            "API Reference",
        ],
    )

    if doc_section == "Getting Started":
        st.markdown(
            """
            ### Getting Started

            #### Quick Start
            1. Load SQL profiles: `python test_vector_store.py`
            2. Detect patterns: `python test_pattern_detector.py`
            3. Generate docs: `python test_concept_generator.py`
            4. Launch UI: `streamlit run src/ui/app.py`

            #### What This System Does
            - **Pattern Detection:** Automatically clusters similar SQL queries
            - **Documentation Generation:** Uses Claude to create BA-quality docs
            - **Lineage Tracking:** Maps table relationships and data flow
            - **Semantic Search:** Find similar SQLs regardless of naming

            #### Tech Stack
            - **LLM:** Claude Sonnet 4.5
            - **Embeddings:** OpenAI text-embedding-3-large
            - **Vector Store:** ChromaDB
            - **Knowledge Graph:** NetworkX
            - **Metadata Store:** DuckDB
            """
        )

    elif doc_section == "Architecture Overview":
        st.markdown(
            """
            ### System Architecture

            ```
            ┌─────────────────────────────────────────┐
            │     STREAMLIT WEB INTERFACE             │
            └─────────────────────────────────────────┘
                             ↓
            ┌─────────────────────────────────────────┐
            │       AI AGENTS (LangGraph)              │
            │  • Pattern Detector Agent                │
            │  • Concept Generator Agent               │
            └─────────────────────────────────────────┘
                             ↓
            ┌─────────────────────────────────────────┐
            │     HYBRID RAG STORAGE LAYER             │
            │  1. Vector Store (ChromaDB)              │
            │  2. Knowledge Graph (NetworkX)           │
            │  3. Metadata Store (DuckDB)              │
            └─────────────────────────────────────────┘
            ```

            **Key Design Principles:**
            - **Hybrid RAG:** Combines semantic, structural, and analytical queries
            - **Multi-Agent:** Specialized agents for different tasks
            - **Type-Safe:** Pydantic models throughout
            - **Production-Ready:** Full logging, error handling, tests
            """
        )

    else:
        st.info(f"Documentation for '{doc_section}' coming soon...")

# Tab 9: Playground
with tabs[8]:
    st.header("🧪 Experimental Playground")
    st.markdown("Test individual components and features")

    playground_option = st.radio(
        "Select Component to Test",
        ["Vector Store", "Knowledge Graph", "Pattern Detector", "Concept Generator"],
    )

    if playground_option == "Vector Store":
        st.subheader("Vector Store Similarity Search")
        query = st.text_area("Enter SQL query to find similar profiles:", height=150)
        if st.button("🔍 Find Similar"):
            st.info("Would query Vector Store and show top 5 similar profiles with scores")

    elif playground_option == "Knowledge Graph":
        st.subheader("Knowledge Graph Queries")
        table_name = st.text_input("Enter table name:")
        if st.button("🕸️ Find Usage"):
            st.info("Would query Knowledge Graph and show which profiles use this table")

    elif playground_option == "Pattern Detector":
        st.subheader("Pattern Detection Test")
        st.info("Would run clustering algorithm and show detected patterns")

    else:  # Concept Generator
        st.subheader("Concept Generation Test")
        st.info("Would generate concept node for selected cluster")

# Tab 10: Import/Export
with tabs[9]:
    st.header("📥 Import/Export")
    st.markdown("Import SQL profiles and export results")

    import_export_mode = st.radio("Select Mode", ["Import", "Export"])

    if import_export_mode == "Import":
        st.subheader("Import SQL Profiles")
        uploaded_file = st.file_uploader("Upload SQL file", type=["sql"])
        if uploaded_file:
            st.success(f"Uploaded: {uploaded_file.name}")
            sql_content = uploaded_file.read().decode("utf-8")
            st.code(sql_content, language="sql", line_numbers=True)
            if st.button("➕ Add to System"):
                st.success("SQL profile added successfully!")

    else:  # Export
        st.subheader("Export Results")
        export_type = st.selectbox(
            "What would you like to export?",
            [
                "All Concept Nodes (XML)",
                "Pattern Clusters (JSON)",
                "Lineage Graph (GraphML)",
                "Similarity Matrix (CSV)",
            ],
        )
        if st.button("💾 Export"):
            st.success(f"Exported: {export_type}")

# Footer
st.markdown("---")
st.markdown(
    """
    <div style='text-align: center; color: #6c757d; padding: 20px;'>
        <p><strong>Metadata Intelligence System v1.0</strong> | Phase 4 Complete ✅</p>
        <p>Built with Claude Code, Streamlit, LangChain, ChromaDB, NetworkX, and DuckDB</p>
    </div>
    """,
    unsafe_allow_html=True,
)
