# Langfuse skill audit

- Requested skill installed: C:/Users/ADMIN/.codex/skills/langfuse from https://github.com/langfuse/skills/tree/main/skills/langfuse.
- Followed SKILL.md plus references/instrumentation.md and references/cli.md.
- Fresh docs read: https://langfuse.com/docs/observability/best-practices.md and https://langfuse.com/integrations/frameworks/google-adk.md.
- SDK 4.18.0, google-adk 2.16.1, openinference instrumentation 1.1.12.
- Keep Langfuse 4.x because requirements.txt explicitly pins >=4,<5 and course prohibits changing requirements. Do not silently migrate this lab to 5.x.

## Implementation reviewed

CP1 uses framework instrumentation before creating agents, required trace names/tags/metadata, session state for researcher -> writer, and precreated trace ID shared with numeric feedback. Environment loads before importing Langfuse, and client flushes in finally. No credentials are included in trace input or metadata.

The provided mock tracing module records model, input/output token counts, simulated cost, ticket input/output, lookup tool result/error, user/session, bundle digest/version, run/dataset metadata and quality scores; caller flushes at the end. This module is locked by lab rules and unchanged.

## Remaining gaps

- End-to-end verified after user fixed credentials: CP1 completed, eval and release paths executed with tracing enabled. Official CLI retrieved 521 observations; automated assertions verified named tags/metadata, agent types, pipeline tokens, score linkage and all 60 baseline/candidate/hotfix standalone traces. See langfuse-server-verification.txt.
- Existing locked mock hierarchy nests a lookup tool under its generation. Current best-practice docs prefer tool and generation as siblings under an orchestrating agent/span. Preserve original lab module rather than modify a protected file; record this gap for any production follow-up.
- Mock generations use synthetic tokens/cost and simulated latency metadata. Actual span duration is local execution, not model production latency. Mock data is fictional; do not treat it as real customer behavior.
- Four CP1 screenshots, v1 version filter, two baseline errors, v1/v2 comparison and two hotfix tool errors captured from the authenticated Langfuse UI.

## Authentication verification

SDK auth_check and official @langfuse/cli api projects list both returned 401. Tested the documented JP, EU and US endpoints with Basic and Bearer/project-id authentication: all returned 401. No key values are recorded here. Check a valid project-scoped public/secret pair and the project's actual region.

## Verification result

Completed CP1 and actual evaluations/releases, flushed, retrieved modern observations and scores with official CLI, checked required attributes, and saved real trace IDs plus UI screenshots. Remaining protected mock hierarchy deviation is explicitly documented above; no claim of changing a locked module. Initial 401 was resolved by corrected credentials, not by installing the skill.
