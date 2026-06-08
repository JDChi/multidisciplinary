---
name: research-memory
description: Use when answering multidisciplinary professional questions, searching this project's local knowledge base, doing web-backed research, or writing reusable research conclusions into `knowledge/`.
---

# Research Memory

Use this skill to answer with local memory first, search the web when needed, and capture reusable multidisciplinary knowledge.

## When To Use

- The user asks a non-trivial conceptual, scientific, psychological, physiological, medical, mathematical, technical, or multidisciplinary question.
- The user asks for current research, professional sources, evidence, citations, or web search.
- The answer may reuse or update material in `knowledge/`.
- A conversation produces a conclusion worth remembering for future questions.

## Local Recall Workflow

1. Build a short query from the user's question.
2. Search local knowledge:

```bash
python3 scripts/knowledge_index.py search "<query>" --limit 5
```

3. If results look relevant, read the best 1-3 Markdown files under `knowledge/`.
4. Answer using the local notes plus current reasoning.
5. If useful, mention that the conclusion came from local knowledge.

## When Local Knowledge Has No Match

- For ordinary, stable, low-risk questions: answer from existing knowledge and optionally say the local knowledge base has no matching note yet.
- For current facts, professional literature, medicine, psychology, physiology, neuroscience, safety, law, finance, or explicit search requests: use web search before answering.
- Prefer primary or authoritative sources for high-stakes and scientific claims.
- Keep uncertainty visible. Do not turn weak or mixed evidence into certainty.

## Capture Workflow

Capture only reusable knowledge. Do not write a note for every casual answer.

1. Choose a concise lowercase hyphenated filename:

```text
knowledge/YYYY-MM-DD-topic.md
```

2. Write minimal frontmatter:

```yaml
---
disciplines:
  - neuroscience
  - psychology
description: "One sentence that helps future retrieval decide whether this note is relevant."
---
```

3. Use a body structure like:

```markdown
# Human Readable Title

## Original Question
- The user-facing question or topic that led to the note.

## Short Answer
- The reusable conclusion.

## Multidisciplinary View
- The most relevant disciplinary lenses and how they connect.

## Evidence And Sources
- Source links and short notes on why each source matters.

## Uncertainty
- What is still unclear, contested, or context-dependent.

## Useful Follow-ups
- Questions that would naturally extend this note.
```

4. Validate after writing or editing:

```bash
python3 scripts/knowledge_index.py check
```

## Frontmatter Rules

- `disciplines` is required and must be a non-empty list.
- `description` is required and must be a non-empty string.
- Do not add title, slug, dates, source counts, evidence levels, or keywords to frontmatter unless the project rules change.
- Put detailed context and sources in the Markdown body.

## Boundaries

- Do not use local knowledge as the only source for high-risk or time-sensitive claims when current verification is needed.
- Do not create duplicate notes when an existing note can be updated.
- Do not capture private or sensitive user details unless the user explicitly asks for durable memory.
- Do not introduce SQLite, vector databases, or extra metadata for the first version.
