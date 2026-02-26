---
description: Perform a non-destructive cross-artifact consistency and quality analysis across spec.md, plan.md, and tasks.md after task generation.
---

## User Input

```text
$ARGUMENTS
```

You **MUST** consider the user input before proceeding (if not empty).

## Goal

Identify inconsistencies, duplications, ambiguities, and underspecified items across the three core artifacts (`spec.md`, `plan.md`, `tasks.md`) before implementation. This command MUST run only after `/tasks` has successfully produced a complete `tasks.md`.

## Operating Constraints

**STRICTLY READ-ONLY**: Do **not** modify any files. Output a structured analysis report.

**Constitution Authority**: The project constitution (`.specify/memory/constitution.md`) is **non-negotiable** within this analysis scope. Constitution conflicts are automatically CRITICAL.

## Execution Steps

### 1. Initialize Analysis Context

Run `.specify/scripts/bash/check-prerequisites.sh --json --require-tasks --include-tasks` once from repo root and parse JSON for FEATURE_DIR and AVAILABLE_DOCS. Derive absolute paths:

- SPEC = FEATURE_DIR/spec.md
- PLAN = FEATURE_DIR/plan.md
- TASKS = FEATURE_DIR/tasks.md

Abort with an error message if any required file is missing.

### 2. Load Artifacts (Progressive Disclosure)

Load only the minimal necessary context from each artifact:

**From spec.md:** Overview, Functional Requirements, Non-Functional Requirements, User Stories, Edge Cases
**From plan.md:** Architecture/stack choices, Data Model references, Phases, Technical constraints
**From tasks.md:** Task IDs, Descriptions, Phase grouping, Parallel markers [P], Referenced file paths
**From constitution:** Load `.specify/memory/constitution.md` for principle validation

### 3. Build Semantic Models

Create internal representations (do not include raw artifacts in output):
- **Requirements inventory**: Each functional + non-functional requirement with a stable key
- **User story/action inventory**: Discrete user actions with acceptance criteria
- **Task coverage mapping**: Map each task to one or more requirements or stories
- **Constitution rule set**: Extract principle names and MUST/SHOULD normative statements

### 4. Detection Passes

Focus on high-signal findings. Limit to 50 findings total.

- **A. Duplication Detection**: Identify near-duplicate requirements
- **B. Ambiguity Detection**: Flag vague adjectives lacking measurable criteria, unresolved placeholders
- **C. Underspecification**: Requirements with missing measurable outcome, user stories missing acceptance criteria
- **D. Constitution Alignment**: Any requirement or plan element conflicting with a MUST principle
- **E. Coverage Gaps**: Requirements with zero associated tasks, tasks with no mapped requirement
- **F. Inconsistency**: Terminology drift, data entity mismatches, task ordering contradictions

### 5. Severity Assignment

- **CRITICAL**: Violates constitution MUST, missing core spec artifact, or requirement with zero coverage
- **HIGH**: Duplicate or conflicting requirement, ambiguous security/performance attribute
- **MEDIUM**: Terminology drift, missing non-functional task coverage
- **LOW**: Style/wording improvements, minor redundancy

### 6. Produce Compact Analysis Report

Output a Markdown report (no file writes) with findings table, coverage summary, constitution alignment issues, unmapped tasks, and metrics.

### 7. Provide Next Actions

- If CRITICAL issues exist: Recommend resolving before `/implement`
- If only LOW/MEDIUM: User may proceed with improvement suggestions

### 8. Offer Remediation

Ask the user: "Would you like me to suggest concrete remediation edits for the top N issues?" (Do NOT apply them automatically.)

## Language Requirements

**IMPORTANT**: All deliverables (analysis reports and all communication) MUST be in **Chinese**.

- Write the entire analysis report in Chinese
- Write all findings, recommendations, and summaries in Chinese
- Write all communication with the user in Chinese
- Technical terms, file paths, and code references should remain in English for clarity
- Severity levels (CRITICAL, HIGH, MEDIUM, LOW) may remain in English

## Operating Principles

- **Minimal high-signal tokens**: Focus on actionable findings
- **Progressive disclosure**: Load artifacts incrementally
- **NEVER modify files** (this is read-only analysis)
- **NEVER hallucinate missing sections**
- **Prioritize constitution violations** (these are always CRITICAL)

## Context

$ARGUMENTS
