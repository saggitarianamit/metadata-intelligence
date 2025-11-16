"""Concept Generator Agent - Uses Claude Sonnet 4.5 to generate BA documentation.

This agent takes SQL clusters and generates comprehensive concept node documentation
using Claude's advanced reasoning capabilities.

Example:
    agent = ConceptGeneratorAgent()
    concept_node = agent.generate_concept_node(cluster, profiles)
    # Returns ConceptNode with context, instructions, rules, gaps, etc.
"""

import os
import re
from pathlib import Path
from typing import List, Optional

from anthropic import Anthropic
from loguru import logger

from src.domain.datanet import ConceptNode, Profile, SQLCluster


class ConceptGeneratorAgent:
    """Agent that generates concept nodes using Claude Sonnet 4.5.

    This agent combines:
    1. SQL cluster analysis (pattern, tables, logic)
    2. Sample SQL code from the cluster
    3. Example concept node template
    4. Claude Sonnet 4.5's reasoning to generate BA-quality docs

    The output includes context, instructions, business rules, examples,
    and critically - gaps that need human BA review.

    Attributes:
        client: Anthropic API client
        api_key: Anthropic API key
    """

    def __init__(self, api_key: Optional[str] = None):
        """Initialize Concept Generator Agent.

        Args:
            api_key: Anthropic API key (defaults to ANTHROPIC_API_KEY env var)

        Raises:
            ValueError: If API key not found in environment
        """
        self.api_key = api_key or os.getenv("ANTHROPIC_API_KEY")
        if not self.api_key:
            raise ValueError(
                "ANTHROPIC_API_KEY not found in environment. "
                "Please set it in your .env file."
            )

        self.client = Anthropic(api_key=self.api_key)
        logger.info("ConceptGeneratorAgent initialized with Claude Sonnet 4.5")

    def generate_concept_node(
        self,
        cluster: SQLCluster,
        profiles: List[Profile],
        example_concept_path: str = "data/concept_examples/core_cycle_aggregation.xml",
    ) -> ConceptNode:
        """Generate concept node from SQL cluster using Claude.

        Args:
            cluster: SQLCluster with pattern information
            profiles: List of Profile objects in the cluster
            example_concept_path: Path to example concept node for few-shot learning

        Returns:
            ConceptNode with generated documentation

        Raises:
            Exception: If Claude API call fails
        """
        logger.info(f"Generating concept node for cluster: {cluster.cluster_name}")

        # Load example concept node
        example_xml = self._load_example_concept(example_concept_path)

        # Prepare cluster profiles for context
        cluster_profiles = [p for p in profiles if p.profile_id in cluster.profile_ids]

        # Build prompt with cluster analysis
        prompt = self._build_generation_prompt(cluster, cluster_profiles, example_xml)

        # Call Claude API
        logger.info("Calling Claude Sonnet 4.5 API...")
        response = self._call_claude(prompt)

        # Parse response into ConceptNode
        concept_node = self._parse_response(response, cluster)

        logger.info(f"Generated concept node: {concept_node.concept_name}")
        logger.info(f"Confidence: {concept_node.confidence_score:.2%}")
        logger.info(f"Gaps identified: {len(concept_node.gaps)}")

        return concept_node

    def _load_example_concept(self, path: str) -> str:
        """Load example concept node XML.

        Args:
            path: Path to example XML file

        Returns:
            XML content as string, or empty string if file not found
        """
        example_path = Path(path)
        if not example_path.exists():
            logger.warning(f"Example concept not found: {path}")
            return ""

        with open(example_path, "r") as f:
            content = f.read()

        logger.debug(f"Loaded example concept from {path} ({len(content)} chars)")
        return content

    def _build_generation_prompt(
        self, cluster: SQLCluster, profiles: List[Profile], example_xml: str
    ) -> str:
        """Build prompt for Claude to generate concept node.

        Args:
            cluster: SQLCluster with pattern metadata
            profiles: List of Profile objects to use as examples
            example_xml: Example concept node XML

        Returns:
            Complete prompt for Claude
        """
        # Get SQL samples (first 3 profiles for context)
        sql_samples = []
        for i, profile in enumerate(profiles[:3], 1):
            # Truncate very long SQL (keep first 100 lines)
            sql_lines = profile.sql_code.split("\n")
            if len(sql_lines) > 100:
                sql_preview = "\n".join(sql_lines[:100]) + "\n... (truncated)"
            else:
                sql_preview = profile.sql_code

            sql_samples.append(
                f"### Profile {i}: {profile.name}\n```sql\n{sql_preview}\n```"
            )

        sql_context = "\n\n".join(sql_samples)

        prompt = f"""You are a Business Analyst expert creating concept node documentation for SQL patterns.

I have detected a SQL pattern cluster with the following characteristics:

**CLUSTER ANALYSIS:**
- Pattern Name: {cluster.cluster_name}
- Number of Profiles: {len(cluster.profile_ids)}
- Common Tables: {', '.join(cluster.common_tables) if cluster.common_tables else 'No common tables (different schemas)'}
- Common Logic: {cluster.common_logic}
- Similarity Score: {cluster.similarity_score:.3f}
- Variations: {cluster.variations}

**SQL SAMPLES FROM CLUSTER:**
{sql_context}

**YOUR TASK:**
Generate a comprehensive concept node in XML format that documents this SQL pattern family.

**EXAMPLE CONCEPT NODE FORMAT:**
Below is an example of the expected output format and quality:

{example_xml}

**REQUIREMENTS:**
1. **concept_name**: Use "{cluster.cluster_name}" as the base name
2. **context**: Explain what problem this pattern solves and when to use it
3. **instructions**: Provide clear step-by-step guidance for implementing this pattern
4. **business_rules**: Document the core calculation logic and business rules
5. **example_queries**: Include 2-3 example SQL queries showing the pattern
6. **relationships**: Identify relationships to other patterns or concepts
7. **gaps**: List 3-5 specific questions or uncertainties that need BA review

**IMPORTANT:**
- Focus on the PATTERN, not specific table/column names (they vary across implementations)
- Extract the core business logic that's common across all profiles
- Be specific and actionable in the documentation
- Flag genuine gaps where you're uncertain or need domain expertise
- The output must be valid XML matching the example structure

Generate the concept node XML now:"""

        return prompt

    def _call_claude(self, prompt: str, max_tokens: int = 4000) -> str:
        """Call Claude Sonnet 4.5 API.

        Args:
            prompt: The prompt to send to Claude
            max_tokens: Maximum tokens in response

        Returns:
            Claude's response text

        Raises:
            Exception: If API call fails
        """
        try:
            message = self.client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=max_tokens,
                messages=[{"role": "user", "content": prompt}],
            )

            response_text = message.content[0].text
            logger.info(
                f"Claude API call successful ({len(response_text)} chars, "
                f"{message.usage.input_tokens} input tokens, "
                f"{message.usage.output_tokens} output tokens)"
            )
            return response_text

        except Exception as e:
            logger.error(f"Claude API call failed: {e}")
            raise

    def _parse_response(self, response: str, cluster: SQLCluster) -> ConceptNode:
        """Parse Claude response into ConceptNode.

        Args:
            response: Claude's XML response
            cluster: Original SQLCluster for metadata

        Returns:
            Parsed ConceptNode object
        """
        # Extract XML if wrapped in markdown
        xml_content = response
        if "```xml" in response:
            xml_content = response.split("```xml")[1].split("```")[0].strip()
        elif "```" in response:
            xml_content = response.split("```")[1].split("```")[0].strip()

        # Extract key sections (simple parsing - could use lxml for production)
        context = self._extract_section(xml_content, "context")
        instructions = self._extract_section(xml_content, "instructions")
        business_rules = self._extract_section(xml_content, "business_rules")
        examples = self._extract_section(xml_content, "example_queries")
        relationships = self._extract_section(xml_content, "relationships")
        gaps_text = self._extract_section(xml_content, "gaps")

        # Parse gaps into list
        gaps = []
        if gaps_text:
            # Extract individual gap items
            gap_matches = re.findall(r"<gap>(.*?)</gap>", gaps_text, re.DOTALL)
            gaps = [g.strip() for g in gap_matches]

        # Parse business rules into list
        rules = []
        if business_rules:
            rule_matches = re.findall(r"<rule>(.*?)</rule>", business_rules, re.DOTALL)
            rules = [r.strip() for r in rule_matches]

        # Create ConceptNode (matching actual domain model)
        concept_node = ConceptNode(
            concept_id=f"CONCEPT_{cluster.cluster_id}",
            concept_name=cluster.cluster_name,
            context=context or "Context not generated",
            instructions=instructions or "Instructions not generated",
            examples=[],  # Could parse examples from XML
            rules=rules,
            output_format="Analytics table with entity-cycle-metrics structure",
            metric_relationships={},  # Could parse from XML
            source_profile_ids=cluster.profile_ids,
            source_cluster_id=cluster.cluster_id,
            confidence_score=self._calculate_confidence(gaps, cluster),
            gaps=gaps,
            related_concepts=[],  # Could parse from XML
            metadata={"generated_xml": xml_content, "cluster_similarity": cluster.similarity_score},
        )

        logger.debug(f"Parsed concept node: {len(rules)} rules, {len(gaps)} gaps")
        return concept_node

    def _extract_section(self, xml: str, section_name: str) -> Optional[str]:
        """Extract content from XML section.

        Args:
            xml: Full XML content
            section_name: Name of section to extract

        Returns:
            Section content, or None if not found
        """
        # Try to find section with tags
        pattern = f"<{section_name}>(.*?)</{section_name}>"
        match = re.search(pattern, xml, re.DOTALL)

        if match:
            content = match.group(1).strip()
            # Remove CDATA if present
            content = re.sub(r"<!\[CDATA\[(.*?)\]\]>", r"\1", content, flags=re.DOTALL)
            return content.strip()

        return None

    def _calculate_confidence(self, gaps: List[str], cluster: SQLCluster) -> float:
        """Calculate confidence score based on gaps and cluster quality.

        Args:
            gaps: List of identified gaps
            cluster: Original SQLCluster

        Returns:
            Confidence score (0-1)
        """
        # Start with cluster similarity
        base_confidence = cluster.similarity_score

        # Reduce confidence based on number of gaps
        gap_penalty = len(gaps) * 0.05  # 5% per gap

        # Adjust for cluster size (larger clusters = more confidence)
        size_bonus = min(len(cluster.profile_ids) * 0.02, 0.1)  # Max 10% bonus

        confidence = base_confidence + size_bonus - gap_penalty

        # Clamp to [0, 1]
        return max(0.0, min(1.0, confidence))
