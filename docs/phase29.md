# Phase 29 — Governance and Privacy

## Setup

1. Apply `database/migrations/phase29.sql` after the Phase 27 catalogue migration.
2. Sign in and open `phase29.php`.

## Features

- Scan Phase 27 column names for possible sensitive-data categories and review suggestions.
- Record classification, masking, retention, access, and sharing policy notes.
- Preview partial, email, and full-redaction masking.
- Request access to another user's catalogue asset; the asset owner or an administrator can review the request.

## Boundaries

The scanner checks column names only and requires human review. Policies and access decisions are records and do not automatically enforce database permissions. Masking is a preview and does not alter source data or exports. Continue to use database least-privilege accounts and configure encryption, backups, retention, and legal compliance separately.
