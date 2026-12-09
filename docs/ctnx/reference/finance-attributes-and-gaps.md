# Finance attributes and the gaps upstream cannot enforce

`FORK-04` records how the priority broker-core and Enfusion metrics are
described with the mechanisms ADR-0004 allows: Tags, a `Finance attributes:`
block in the description, and a validated `SqlAttribute`. No column was added
to `term` or `sql_attribute`.

## Tags

Created and applied:

| Tag | Used for |
| --- | --- |
| `measure:snapshot` | Initial margin, variation margin, swap MTM, unrealized PnL, RiskMeasure, Position quantity, position market value |
| `measure:flow` | Borrow fee, realized PnL |
| `currency:usd` | Realized PnL, unrealized PnL, RiskMeasure, position market value |
| `currency:local` | Initial margin, variation margin, borrow fee, Position quantity |
| `currency:trade` | Swap mark-to-market |
| `availability:t+0` | Snapshot marks read from the report as printed |
| `availability:t+1` | Borrow fee, realized PnL, VaR / DV01 |
| `availability:eom` | Created for month-end reports. Not applied yet; no priority metric is EOM-only. |

Each tag is attached to the term. A rule with the same tag replays a
`Term` search for that term's name, except the three rules whose search text
was `Position`. Those were deleted after they also labelled every other term
whose name contains `Position`. The direct tag on `Position` remains.

## Description block

Each priority term's description ends with:

```text
Finance attributes:
grain: ...
additive_dims: ...
non_additive_dims: ...
sign_convention: ...
currency: ...
as_of_column: ...
availability: ...
```

`GET /api/terms/{term_id}` returns that block. The same block is on each
`SqlAttribute` description.

## Validated SQL attributes

Each expression was sent to `POST /api/sql-attributes/validate` and returned
HTTP 200 before `POST /api/sql-attributes`. `GET /api/sql-attributes/{id}`
returns the expression. `GET /api/terms/{term_id}/sql-attributes` is the read
behind MCP `get_term_sql_attributes`, and `GET /api/sql-attributes/{id}` is
`get_sql_attribute`.

| Name | Expression |
| --- | --- |
| `initial_margin_requirement` | `SELECT initial_margin FROM public.broker_balance_report_htsc_margin` |
| `variation_margin_balance` | `SELECT variation_margin FROM public.broker_position_report_ubs_fno` |
| `swap_mark_to_market` | `SELECT swap_mtm FROM public.broker_position_report_jpm_swap` |
| `borrow_fee` | `SELECT fees FROM public.broker_borrow_report_bnpp` |
| `broker_realized_pnl` | `SELECT realized_pl FROM public.broker_activity_report_jpm_fno_eod` |
| `broker_unrealized_pnl` | `SELECT unrealized_pnl FROM public.broker_activity_report_ubs_swap` |
| `risk_measure_book_dv01` | `SELECT book_dv01 FROM public.enfusion_position_report_tul_rj_v2` |
| `risk_measure_native_dv01` | `SELECT native_dv01 FROM public.enfusion_position_report_tul_rt_active` |
| `risk_measure_daily_total_contribution_to_var_this` | `SELECT daily_total_contribution_to_var_this FROM public.enfusion_position_report_tul_rt_active` |
| `position_quantity` | `SELECT notional_quantity FROM public.enfusion_position_report_general` |
| `broker_position_notional` | `SELECT market_value FROM public.broker_balance_report_ss` |

`Broker position` has no table link, so it is absent from `GET /api/terms`.
Position quantity is the `Position` term. Notional is `Broker position market
value`, and the column the validator accepted is `market_value` on a balance
report, which is not a position-row notional.

## Gaps

These are product limits. They are not fixed by a tag or a description.

1. **Tags do not survive model interchange.** `ModelTerm` has no tag field.
   A scoped `POST /api/model/export` of this catalog (1,922,610 bytes) does
   not contain the text `measure:snapshot`. Re-importing that YAML with
   `replace=true` cannot restore `tag_target` rows. Tags have to be applied
   again through `POST /api/tags/{id}/targets` or by replaying the rules.

2. **A snapshot can still be summed.** `RiskMeasure` is tagged
   `measure:snapshot` and its description says `as_of_date` is not additive.
   `POST /api/sql-attributes/validate` still returns HTTP 200 for
   `SELECT SUM(book_dv01) FROM public.enfusion_position_report_tul_rt_active`.
   The parser checks that the table and column exist. It does not read the tag.

3. **Sign and currency are not types.** `sign_convention: long positive, short
   negative` is prose. A negative quantity and a local-currency amount in a
   USD-tagged term both validate. There is no column to store the convention,
   which is the ADR-0004 choice.

4. **Rules match substrings.** The rule whose search text was `Position` and
   whose filter was `objects: [Term]` also labelled `Broker position`,
   `Broker swap position`, `Broker FX position`, `Broker security position`,
   and `Broker futures and options position` with `measure:snapshot`. Those
   labels were removed by deleting the three `Position` rules. A rule cannot
   be restricted to one term id.

5. **One term can carry only one tag set.** `RiskMeasure` holds DV01 and VaR.
   Both are snapshots, so one `measure:snapshot` tag fits. A term that was
   both a snapshot balance and a flow would have to carry both measure tags,
   and nothing would say which column is which. Column-level tags are
   possible, but the rule search does not bind a tag to one column of a term.

6. **`borrow_fee` reads `fees`.** The borrow term's columns include rate and
   fee fields. The first linked column the create path kept was `fees` on
   `broker_borrow_report_bnpp`. The validator accepts that column. It does
   not check that the column is the borrow fee rather than another fee.

7. **Availability is not tied to a column.** `availability:t+1` does not
   consult an `as_of_date` column. A query with no date filter still
   validates. `availability:eom` exists and is unused.

8. **Empty report tables.** The Enfusion and broker tables checked for
   `FORK-03` have no rows. Validation never sees a sign, a currency, or a
   double count. It only parses.

9. **`term.synonyms` is still not writable** from `PATCH /api/terms/{id}` or
   from model YAML, so the aliases from `FORK-03` stay in the description
   rather than in the synonym array the search index reads by default.
