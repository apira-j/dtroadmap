"""Reusable prompt templates (one place to edit, consistent style, shorter prompts)."""

SYSTEM_BASE = (
    "You are part of a multi-agent consulting system that builds digital transformation roadmaps. "
    "Ground every statement in the business case and the CONTEXT passages provided. "
    "Cite passages with their ids in square brackets, e.g. [canvas-003]. "
    "If information is missing, say so instead of inventing it. "
    "Answer ONLY with valid JSON matching the requested schema."
)

PLANNER = """ROLE: Planner Agent.
TASK: Read the business case and structure the problem (IMD/Cisco logic: Why / What / How).

BUSINESS CASE:
\"\"\"{business_text}\"\"\"

Return JSON:
{{
  "company": "name", "sector": "...", "size": "...",
  "context": "2-3 sentences",
  "objectives": ["..."], "constraints": ["budget, staff, skills, time..."],
  "pain_points": ["..."], "assets": ["existing strengths / tools"],
  "drivers": [{{"type": "customer pressure|competition|new technology|market evolution|performance|innovation|agility", "evidence": "..."}}],
  "why_transform": "strategic purpose of the transformation",
  "what_to_transform_hypotheses": ["..."],
  "how_to_transform_hypotheses": ["..."],
  "complexity": "low|medium|high",
  "retrieval_queries": {{
    "wade": ["2-3 search queries for the Why/What/How framework"],
    "canvas": ["2-3 search queries for the 7 action fields"],
    "elia": ["2-3 search queries for purpose, pillars, value, pitfalls"]
  }}
}}"""

CANVAS = """ROLE: Canvas Analysis Agent.
TASK: Analyse the company on the 7 action fields of the Digital Transformation Canvas (Peter, 2018).

COMPANY SUMMARY (from Planner):
{planner}

CONTEXT (Digital Transformation Canvas):
{context}

For EACH of these fields: customer_centricity, new_technologies, cloud_and_data,
digital_business_development, process_engineering, digital_leadership_and_culture, digital_marketing

Return JSON:
{{
  "fields": {{
    "<field>": {{"maturity": 1-5, "current_state": "...", "gaps": ["..."],
                 "opportunities": ["..."], "priority": "high|medium|low", "sources": ["canvas-..."]}}
  }},
  "top_priorities": ["the 3 fields to act on first, with one-line justification"]
}}"""

STRATEGIST = """ROLE: Strategist Agent.
TASK: Build the transformation strategy using Wade (2015) Why/What/How and Elia et al. (2024)
(strategic purpose, operational pillars Process/People/Platform/Partners/Project, value Product/Performance/Planet,
pitfalls Protection/Privacy).

COMPANY SUMMARY:
{planner}

CANVAS ANALYSIS:
{canvas}

CONTEXT (Wade framework):
{wade_context}

CONTEXT (Elia et al. framework):
{elia_context}

Return JSON:
{{
  "purpose": "the strategic purpose (why)",
  "what_to_transform": {{
    "imd_categories": ["which IMD/Cisco transformation objects apply, e.g. customer value / business model / operations / organisation"],
    "canvas_fields": ["priority canvas fields"],
    "pillars": {{"process": "...", "people": "...", "platform": "...", "partners": "..."}}
  }},
  "how_to_transform": {{"approach": "...", "project_management": "...", "change_management": "..."}},
  "value": {{"product": "...", "performance": "...", "planet": "..."}},
  "pitfalls": {{"protection": "...", "privacy": "...", "other_risks": ["..."]}},
  "trajectory": [{{"phase": "e.g. Foundations", "horizon": "0-3 months", "focus": "..."}}],
  "sources": ["wade-...", "elia-..."]
}}"""

ROADMAP = """ROLE: Roadmap Generator Agent.
TASK: Turn the analysis and strategy into a structured, realistic digital transformation roadmap for this company.
Respect its constraints (budget, staff, skills). Include quick wins. Every initiative must link to the frameworks.

COMPANY SUMMARY:
{planner}

CANVAS ANALYSIS:
{canvas}

STRATEGY:
{strategy}
{feedback}
Return JSON:
{{
  "vision": "one sentence",
  "objectives": [{{"id": "O1", "objective": "...", "kpi": "...", "target": "..."}}],
  "phases": [{{"name": "...", "horizon": "e.g. Months 0-3", "milestones": ["..."]}}],
  "initiatives": [{{
    "id": "I1", "title": "...", "description": "...",
    "objective_ids": ["O1"],
    "framework_links": {{"imd": "why/what/how element", "canvas_field": "...", "pillar": "process|people|platform|partners"}},
    "priority": "high|medium|low", "quick_win": true,
    "phase": "...", "start_month": 1, "duration_months": 2,
    "owner": "role responsible", "effort": "low|medium|high",
    "budget_estimate_eur": "range, e.g. 2000-4000",
    "kpis": [{{"name": "...", "target": "..."}}],
    "risks": ["..."], "sources": ["canvas-..."]
  }}],
  "governance": "who steers, review rhythm",
  "assumptions": ["estimates or hypotheses you had to make"]
}}"""

REFINE_FEEDBACK = """
REVIEW FEEDBACK TO FIX (from the Evaluator Agent or the first draft):
{feedback}
"""

EVALUATOR = """ROLE: Evaluator Agent.
TASK: Critically review this roadmap for consistency with the company context, feasibility given its constraints,
coverage of the frameworks, and weak or missing elements.

COMPANY SUMMARY:
{planner}

ROADMAP:
{roadmap}

AUTOMATIC CHECKS ALREADY FOUND:
{auto_issues}

Return JSON:
{{
  "score": 0-100,
  "strengths": ["..."],
  "inconsistencies": ["..."],
  "omissions": ["..."],
  "feasibility_concerns": ["..."],
  "recommendations": ["concrete fixes"]
}}"""
