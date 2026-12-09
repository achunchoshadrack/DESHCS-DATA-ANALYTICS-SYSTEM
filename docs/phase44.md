# Phase 44 — Advanced Natural Language Analytics & AI Query Assistant

## Overview
Phase 44 adds a local-first conversational query interface to the existing Phase 43 CSV intelligence workspaces. Open `phase44.php?id=<workspace-id>` from a Phase 43 workspace.

## Capabilities
- Dataset-aware column recognition.
- Numeric comparisons and explicit categorical filters.
- Aggregations: count, average, sum, minimum, maximum, median and standard deviation.
- Group-by queries and top-value queries.
- Missing-value summaries and pairwise Pearson correlation tables.
- Illustrative SQL previews with quoted identifiers and escaped literals.
- Follow-up context for references such as “it” and “that”.
- Per-user conversation history, capped at 50 turns.

## Installation
1. Copy the Phase 44 files into the existing project, preserving folders.
2. Keep the existing `config/python.php` executable configuration and Python dependencies from Phase 43.
3. Ensure PHP can execute Python through `proc_open` and can write to `storage/phase43`.
4. Sign in, open `phase43.php`, select an existing workspace, then open `phase44.php?id=<workspace-id>`.
5. Apply `database/migrations/phase44.sql` only as a documentation/check step; it intentionally creates no table.

## Security and privacy
- The engine reads only `source.csv` from the authenticated user's Phase 43 workspace.
- Workspace IDs are validated and paths are rooted beneath the current user's storage directory.
- Conversation logs are stored as `phase44_conversation.json` inside that private workspace.
- No dataset data or prompts are transmitted to an external AI provider.
- SQL is a preview, never executed. Filters are recognized from a limited explicit grammar; unsupported wording falls back to a row count and suggestions.

## Limitations
- CSV only; up to 250,000 rows are loaded into memory.
- Natural-language parsing is deterministic and rule-based, not a general-purpose LLM.
- Date/time semantics, arbitrary nested Boolean expressions, joins, and free-form SQL are not supported.
- Categorical filters require the explicit pattern `where <column> is <value>`.
- “Median” SQL preview is a generic AVG placeholder for portability and must not be treated as equivalent to the computed median. Verify dialect-specific SQL before use.
- Multi-step follow-up context is lightweight: it carries the last referenced column/group/aggregation, not a full semantic conversation state.
- Live MySQL, browser, and multi-user integration testing must be completed in the deployment environment.
