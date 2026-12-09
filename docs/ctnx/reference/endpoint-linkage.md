# ctnx-data-api endpoint linkage

`FORK-05` links the M2 Endpoint Cards to fork terms. The card file is
`ctnx-ontology/ontology/endpoints/curated.yaml`. The live-name check is
`tests/fixtures/data_api_tools_snapshot.json`. Both lists have the same 69
tool names. No curated tool is missing from the snapshot, and the snapshot
has no tool that the overlay does not name. Nothing outside those two files
was given a tag or a description line.

`custom_analysis` has zero rows, so it holds no external MCP tool stub.

## How a reader sees the link

The term description, and the description of each SQL attribute on that
term, ends with:

```text
Governed endpoints:
- get_var_summary (empty_is_answer: true)
```

`empty_is_answer: false` is written the same way. `GET /api/terms/{term_id}`
and `GET /api/sql-attributes/{id}` return that block. Those are the reads
behind `get_term` and `get_sql_attribute`.

A tag `endpoint:<tool_id>` is also attached when that string is at most 25
characters, which is the tag-name limit. Twelve tools fit:

`get_ceo_pnlss`, `get_var_summary`, `get_var_detail`, `get_dv01_summary`,
`get_dv01_detail`, `get_fx`, `get_fx_history`, `get_rf_summary`,
`get_rf_detail`, `get_pnl_fund`, `get_pnl_pm`, `get_irm_eom_pnl`.

The other linked tools are only in the `Governed endpoints:` block. A name
such as `endpoint:get_enfusion_positions` is 31 characters and `POST /api/tags`
returns HTTP 400. The full tool id is still in the description.

## Which term owns which tools

| Domain | Term | Tools |
| --- | --- | --- |
| Risk | `RiskMeasure` | `get_var_summary`, `get_var_summary_history`, `get_var_detail`, `get_var_detail_history`, `get_dv01_summary`, `get_dv01_summary_history`, `get_dv01_detail`, `get_dv01_detail_history`, `get_dv01_coarse_tenor`, `get_rf_summary`, `get_rf_summary_history`, `get_rf_detail`, `get_rf_detail_history`, `get_stresstest_summary`, `get_stresstest_summary_history`, `get_stresstest_detail`, `get_stresstest_detail_history`, `get_stresstest_ir`, `get_stresstest_fx`, `get_stresstest_commod`, `get_stresstest_eqopt`, plus the two TUL position tools below |
| Ops | `Position` | `get_enfusion_positions`, `get_enfusion_indonesia_positions`, `get_enfusion_philippines_positions`, `get_enfusion_thailand_positions`, `get_enfusion_ml_positions`, `get_enfusion_tul_rt_active`, `get_enfusion_tul_rj_v2` |
| Ops | `Trade` | `get_enfusion_trades`, `get_enfusion_ml_trades`, `get_enfusion_bulk_blotter`, `get_enfusion_transaction_blotter`, `get_enfusion_activity` |
| PnL | `Broker realized PnL` and `Broker unrealized PnL` | `get_pnl_fund`, `get_pnl_pm`, `get_latest_pnl_pm`, `get_ceo_pnlss`, `get_irm_eom_pnl` |
| Treasury | `Broker FX position` | `get_fx`, `get_fx_history` |
| Treasury | `Initial margin requirement` | `get_margincompare_fund` |

The PnL cards do not say realized or unrealized, so both PnL terms carry
the same five tools. The two TUL tools are position reports that also carry
DV01 and VaR columns, so they are on `Position` and `RiskMeasure`.

`GET /api/terms?query=VaR` matches `Variation margin` because the name
filter is a substring of the term name and `Variation` begins with `Var`.
It does not search descriptions. The VaR tools are on `RiskMeasure`.
`GET /api/terms?query=RiskMeasure` returns the `Governed endpoints:` block.

## What was not linked

The other 28 curated tools are outside Risk, Treasury, Ops, and PnL (weekly
performance, metadata, and the rest of the overlay). They are real cards.
They are not attached to a term here.

No tool name was invented. A card that later disappears from a `tools/list`
snapshot should be marked `stale: true` on the `Governed endpoints:` line
and should not be given a new tag. This snapshot has no such card.
