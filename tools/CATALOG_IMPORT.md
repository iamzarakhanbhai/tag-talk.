# Catalog import
Use Python 3 locally, never in the browser. Copy the CSV headers and fill with authorized source data. Categories and formats are pipe-separated. Run `python3 tools/catalog_import.py creators tools/creators.csv` for validation; add `--apply` to insert drafts. Set SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY in a private local environment, never commit credentials. Import creators, brands, then integrations. Existing records are not overwritten. Review sources and publication rights before setting verified_at and published in Supabase. Empty templates contain no real records. A batch can partially succeed if a later request fails; rerun safely after correcting errors.

## Publication rule (December 2026 editorial review)

Imports remain drafts. Publish an editorial creator only together with at least
one verified, published integration linked through `creator_id`. A normal post,
self-description or brand mention does not establish a collaboration. Publishing
creators and integrations together should be one transaction. If the last case is
withdrawn, return the creator to drafts. Run `tools/check_catalog_quality.sql`
after the transaction. The frontend additionally excludes empty editorial profiles.

Registered creators appear in the directory only after adding a portfolio item
with a title and description, image or source link. Their own account remains
available for completing it; the site does not invent an integration for them.

Homepage selection is explicit: `editorial_featured=true`, matching
`featured_month`, and a source publication date in that month. `verified_at` or
import dates must never substitute for publication dates. The active issue is
`TTeditorialMonth` in `catalog-data.js`. Old cases are not a fallback for an empty
current issue. Brand-owned content with an unidentified performer must not be
attached to an arbitrary creator.
