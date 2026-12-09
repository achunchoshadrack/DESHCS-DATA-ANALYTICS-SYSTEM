# Phase 8 — AI-assisted research and project collaboration

## Included

- `ai_assistant.php`: optional OpenAI-compatible `/chat/completions` integration for research-methodology prompts. Disabled by default. The user must explicitly check the external-transmission consent box on every submission. Only the text in the prompt field is sent; no dataset is uploaded or attached automatically.
- `config/ai.php`: reads environment variables and an optional root `.env` file. API credentials are not stored in MySQL or displayed in the UI.
- `project_sharing.php`: project owners can add existing active accounts as `viewer` or `editor`, and remove members.
- `database/migrations/phase8.sql`: creates the `project_members` table.
- `phase8.php`: Phase 8 workspace landing page.

## Installation

1. Back up the application directory and database.
2. Copy the Phase 8 files over the existing Phase 7 installation; do not delete uploads, reports, storage, or the existing database.
3. Run `database/migrations/phase8.sql` once in the `deshcs_data_analytics` database using phpMyAdmin or the MySQL CLI.
4. Copy `.env.example` to `.env` in the project root. Keep `.env` private and never commit it.
5. For an OpenAI-compatible provider, configure `AI_ENABLED=true`, `AI_API_BASE_URL`, `AI_API_KEY`, `AI_MODEL`, and optionally `AI_TIMEOUT`. Leave `AI_ENABLED=false` until the endpoint and data-handling terms have been reviewed. The endpoint should be the API base URL ending in `/v1` (the application appends `/chat/completions`).
6. Ensure PHP cURL is enabled. Restart Apache/PHP after changing environment or extension configuration.
7. Visit `http://deshcs-data-analytics-system.test/phase8.php`.

## Security and privacy

- `.htaccess` denies direct web access to `.env` files when Apache honors the project rules. Prefer placing secrets outside the document root in production.
- Use HTTPS for production. Do not submit passwords, personal identifiers, confidential business data, or sensitive records to external AI providers.
- A consent checkbox is required on every AI submission. The submitted prompt and response are saved in `ai_messages` for the signed-in user's conversation history. Consider retention and deletion policies before production deployment.
- This is a generic OpenAI-compatible chat-completions adapter; not every provider implements the same request/response contract.
- Project membership and owner-managed roles are stored. However, legacy Phase 1–7 routes have not all been upgraded to enforce member access. This release does not promise that a viewer/editor can access every shared project's datasets, reports or analyses. Do not treat membership as a complete organization-wide authorization system.
- The `editor` role is currently a recorded role for the collaboration foundation; full shared editing workflows remain future work.

## Verification

Run PHP lint over all PHP files and `python -m py_compile` over Python engine files. Execute the SQL migration on a backup or test database first. A live provider request and a live Laragon/MySQL/browser test require the user's configured endpoint and local environment and are not performed by this package build.
