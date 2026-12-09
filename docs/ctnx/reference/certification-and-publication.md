# Certification and publication

`FORK-06` is the owner-group check and the publication receipt. Certification
flags are per-row review markers. They are not an atomic release.

## Owner groups

Four groups exist. The account that was checked is a viewer
(`fork-risk-owner@example.com`, local verification account, not a production
roster). The production roster is still open. The groups are the mechanism.

| Group | Role on the group | Why that role |
| --- | --- | --- |
| Risk | `admin` | A member may edit only rows this group owns. `catalog:edit` is what the owner check looks for, and the viewer account role does not have it. |
| Treasury | `admin` | Same. |
| Ops | `admin` | Same. |
| Finance | `admin` | Same. |

The member's own account role stays `viewer`. Membership does not make the
account an admin. `RiskMeasure.owner_id` is the Risk group. `Fund.owner_id`
is the Finance group.

Checked through the Next.js gateway with the viewer's `x-api-key`:

- `PATCH /api/terms/{RiskMeasure}` `{"description_certified": true}` returned
  HTTP 200. A second PATCH set it back to `false` (HTTP 200), so the check
  did not leave the term certified.
- `PATCH /api/terms/{Fund}` `{"description_certified": true}` returned HTTP 403
  `You do not have permission to edit this`.

`PATCH /api/terms/{term_id}` is admitted with `catalog:read`, and the backend
then allows the write only for the account role or the owner group.
`PATCH /api/terms/{term_id}/column-attributes/{attr_id}` requires
`catalog:edit` at the gateway, so a viewer cannot certify a column attribute
through that route even when they own the term. Term
`name_certified` and `description_certified` are the flags an owner group
can toggle. `SqlAttribute.certified` uses the same owner check on its own
PATCH, which is also gated by `catalog:edit` at the gateway.

## How a draft becomes a certified row

1. `ctnx-ontology` keeps `ont:reviewStatus "draft"`. The fork model document
   has no certification field, so `POST /api/model/import` leaves
   `name_certified`, `description_certified`, and `certified` false.
2. A domain owner reads the term in the UI or with `GET /api/terms/{term_id}`.
3. The owner PATCHes `name_certified` and `description_certified` on a term
   they own. An admin can PATCH `certified` on a column attribute or SQL
   attribute.
4. `ctnx-retrieval` and the Data Analyst read those booleans on the term or
   SQL attribute payload. A false flag means the row has not been reviewed.
   It does not withdraw the row from `GET /api/terms` or from MCP.

## These flags are not a release

`name_certified`, `description_certified`, and `certified` are independent
booleans on one row. Setting one does not set the others, does not snapshot
the row, and does not move any other term. There is no fork `release_id`.

`ctnx-ontology` Endpoint Cards and Dataset Cards carry `release_id`. When
`--release-id` is omitted, that field equals `content_version`.
`ctnx-retrieval` indexes that card id. The fork does not store it. A
retrieval release and a fork certification are the same publication only
when someone records both in the receipt below: the card `release_id`, and
the fork term ids whose flags were set. Changing one does not change the
other.

## Staged publication receipt

Follow `skills/nvidia-ontology-management/references/publication.md`. One
receipt, no tokens or connection strings:

| Field | What to record |
| --- | --- |
| Scope | Catalog database id, and the term names or ids in this change. |
| Backup | SHA-256 of the scoped `POST /api/model/export` taken before the write. |
| Input | The model file or the PATCH body, and its SHA-256 when it is a file. |
| Writer | Account role, owner group, and the HTTP status of the write. |
| Diff | Term names, descriptions, certification flags, and SQL text before and after. Not a claim that the YAML bytes match when new rows received new ids. |
| Probes | One positive read of a term that should be present. One negative read or path that should be absent (for example Fund → Limit). |
| Compilation | `GET /api/semantic-compilation/status`. Do not call reset as cleanup. |
| Rollback target | The backup YAML. Re-import it and export again. Say whether the SHA matched, and what catalog rows a replace does not delete. |

A 200 from import or PATCH is not publication. The receipt is publication.
Re-importing the backup restores names that were in that file. It does not
restore tags, and new term ids from the first import are not the ids in the
backup. Say that in the receipt instead of calling the rollback atomic.
