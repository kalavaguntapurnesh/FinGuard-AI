# Phase 8 Database Integration

Revision: `20261228_0003`

Down revision: `20261225_0002`

Added:

- `admin_sessions` with session digest, expiry, revocation and administrator foreign key.
- Derived `analysis_records.threat_category_ids` JSON field.
- Derived `analysis_records.threat_category_mapping_version`.
- Expanded feedback review status constraints.

Migration lifecycle passed on the isolated PostgreSQL test database:

- Upgrade
- Downgrade
- Re-upgrade
- Raw-content column checks
- Foreign-key checks
- Existing application-table checks

The development database was migrated separately on the loopback-only local cluster. No production or development data was destructively deleted.
