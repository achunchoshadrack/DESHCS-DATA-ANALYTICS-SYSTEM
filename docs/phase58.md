# Phase 58 — Enterprise Streaming Automation, Intelligent Alerting & Guarded Self-Healing

## Delivered
- Converts Phase 57 threshold alerts into workspace-scoped incident records.
- Deduplicates active incidents by alert code and cooldown policy.
- Tracks open, acknowledged and resolved incident states.
- Creates bounded recovery request signals for stale observability workers and critical queue backlog.
- Writes a notification outbox for downstream email, SMS or webhook adapters.
- Adds a responsive incident register and policy editor at `phase58.php?id=WORKSPACE_ID`.
- Provides a CLI incident evaluator worker.

## Run

```powershell
python scripts/phase58_incident_worker.py --uid USER_ID --workspace WORKSPACE_ID --once
python scripts/phase58_incident_worker.py --uid USER_ID --workspace WORKSPACE_ID --interval 15
```

## Safety and operating model
The engine does not terminate processes, restart Windows services, modify broker configuration, automatically replay dead letters, or send email/SMS. It writes recovery request records under `storage/phase56/USER_ID/WORKSPACE_ID/recovery-requests/`. An explicitly configured Windows Task Scheduler job or approved supervisor must consume and validate those requests before taking action. This prevents a dashboard process from acquiring host-level privileges.

Incidents and notification outbox records are JSONL files under the workspace's Phase 56 storage. The API requires an authenticated session, validates the dataset workspace against the current user, and protects writes with CSRF tokens. Acknowledgement is an operator workflow; an active alert remains acknowledged until the underlying alert clears.

## Limitations
- No live broker health probe or external monitoring integration is configured automatically.
- Notification outbox requires a separate delivery adapter; no email/SMS/webhook is sent by this phase.
- Recovery requests are signals, not proof that a worker or broker was restarted.
- File-backed state is appropriate only for the existing single shared-filesystem deployment model; it is not a distributed incident database.
- Live MySQL, Windows service restart, and production load tests were not performed.
