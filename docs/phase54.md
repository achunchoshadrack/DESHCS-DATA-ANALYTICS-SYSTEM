# Phase 54 — Enterprise Streaming Intelligence & Distributed Analytics Orchestration

Phase 54 adds a workspace-scoped, file-backed pipeline registry and independent processing offsets for each pipeline and source partition.

## Capabilities

- Pipeline registry with enable/disable state and up to 20 ordered stages.
- Deterministic event filtering, metric rename/scale/derive/drop and metadata tagging.
- Independent pipeline state and output streams; pipelines do not mutate Phase 52 source partitions.
- Eight source partitions, per-pipeline/per-partition locks and configurable batch size.
- Failed records are isolated in per-pipeline dead-letter files.
- Processing, filtering, output and failure counts are exposed in the Phase 54 dashboard.
- Stable `_phase54.pipeline_event_id` based on pipeline ID, event ID, source partition and source byte offset.

## Installation

Extract the Phase 54 package over the existing project, preserving folders. No database migration or additional Python package is required. Open `phase54.php?id=WORKSPACE_ID` from a valid Phase 43 workspace.

## Worker

```powershell
python scripts/phase54_worker.py --uid USER_ID --workspace WORKSPACE_ID --watch --interval 2 --batch-size 500
```

Process one batch and exit:

```powershell
python scripts/phase54_worker.py --uid USER_ID --workspace WORKSPACE_ID --once
```

Optionally process one named pipeline:

```powershell
python scripts/phase54_worker.py --uid USER_ID --workspace WORKSPACE_ID --pipeline a1b2c3d4e5f6 --once
```

## Stage examples

```json
[
  {"type":"filter","metric":"amount","op":"gte","value":10},
  {"type":"multiply_metric","source":"amount","factor":1.05},
  {"type":"derive_metric","source":"amount","target":"amount_with_fee","operation":"add","operand":2},
  {"type":"rename_metric","source":"amount_with_fee","target":"net_amount"},
  {"type":"tag","key":"processed_by","value":"deshcs-phase54"}
]
```

Supported types: `filter`, `rename_metric`, `multiply_metric`, `derive_metric`, `drop_metric`, `tag`. Filter operators: `eq`, `ne`, `gt`, `gte`, `lt`, `lte`, `contains`, `exists`. Derive operations: `add`, `subtract`, `multiply`, `divide`.

## Storage

- Registry: `storage/phase52/USER_ID/WORKSPACE_ID/pipelines/registry.json`
- Pipeline offsets: `.../pipelines/PIPELINE_ID/state/partition-NN.json`
- Output: `.../pipelines/PIPELINE_ID/output/partition-NN.jsonl`
- Failed events: `.../pipelines/PIPELINE_ID/dead-letter/partition-NN.jsonl`

Storage inherits the project's protected `storage/.htaccess` rules. Do not expose this folder through a public static route.

## Delivery semantics and operational notes

Processing is **at-least-once**, not exactly-once. A process crash after output append but before state commit can append a duplicate on restart. Output records therefore carry a stable pipeline event ID for downstream deduplication. A pipeline partition lock coordinates workers on a shared filesystem; it is not a distributed lock service and is unsuitable for multi-host deployments on filesystems with unreliable lock semantics. Keep worker and publisher processes on a reliable local/shared filesystem. Use backups before manual storage changes.

The UI saves pipeline definitions; the Python worker executes them. The current phase does not implement a graphical drag-and-drop canvas, Kafka/RabbitMQ transport, automatic email/SMS alerts, or multi-server orchestration. The API checks login, workspace ownership through the user's Phase 43 workspace path, CSRF for mutations and bounded request size. Live Laragon/browser/concurrent-host testing remains an installation step.
