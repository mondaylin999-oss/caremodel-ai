# Security and privacy

CareModel AI is a prototype. It is not a certified healthcare system and does not claim regulatory compliance.

## Controls implemented

- Password hashing with bcrypt
- JWT authentication
- Organization-level project isolation
- File type allow-list and upload size limits
- Environment-based secrets
- Audit logging
- Restricted generated-SQL execution
- Synthetic demo data only

## LLM disclosure

Demo mode does not send files to an external provider. If a live provider is configured, extracted text may be sent according to that configuration. Do not upload real patient records to this prototype.

## Logging

Profilers record counts, column names, and issue types. They are not intended to dump full clinical records into logs.
