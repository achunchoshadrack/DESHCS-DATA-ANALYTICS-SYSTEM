# Developer notes

- PHP entry points live at the project root.
- Shared bootstrap, helpers and database access live in `app/`.
- Python engine protocol: JSON on stdin, JSON on stdout.
- Database schema is versioned in `database/schema.sql`.
- Keep all uploaded source files outside the public web root for production deployments; the current local scaffold uses protected directories and will be hardened further in the upload phase.
