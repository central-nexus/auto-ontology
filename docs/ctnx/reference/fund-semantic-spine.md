# Fund-domain semantic spine

Curated semantic data for `FORK-03`. No passwords, tokens, or hostnames.
The spine is Terms and ColumnAttributes on tables already in the catalog.
`auto_ontology/dal/schema.py` was not changed.

The report tables in this opsdb copy have no rows (`count(*)` is 0 on the
Enfusion position reports, the activity blotter, `enfusion_pm_dict`, and the
broker position and activity tables that were checked). Cardinality below is
the grain of the table, not a measured key distribution.

## Where each concept lives

| Concept | Term | Population in this copy | Gap |
| --- | --- | --- | --- |
| Fund | `Fund` | `fund_id` and `fund_name` on `enfusion_position_report_eod`; `fund_name` on `enfusion_activity_blotter_report` | No fund master table. `fund` and `fund_code` on other broker reports are named in the description and are not separate terms. |
| Strategy | `Strategy` | `strategy` on the EOD position report, the general position report, the activity blotter, and `enfusion_pm_dict` | No strategy master. `strategy_code` and `strategy_external_id` are aliases in the description. |
| Pod | none | No `pod` column or table | Explicit gap. `PM` is not a stand-in for Pod. |
| PM | `PM` | `pm` on the same four Enfusion tables as Strategy | `enfusion_pm_dict` maps a PM to books and strategies. It is not a person master. |
| Book | `Book` | `book_id` on the PM map, the general position report, and the blotter; `book_name` on those three plus the EOD report | The EOD report has `book_name` and no `book_id`. |
| Position | `Position` | `enfusion_position_report_eod`, `enfusion_position_report_general`, `enfusion_position_report_tul_rt_active` | `Broker position` remains a separate term for broker-reported positions. |
| Trade | `Trade` | `trade_id` on `enfusion_activity_blotter_report` | `enfusion_trade_id` is an alias in the description. |
| Instrument | `Instrument` | `isin` and `ric` on the general position report and the blotter; `ticker` on the blotter; `bbg_symbol` on `broker_position_report_gtja`; `bloomberg_code` on `broker_position_report_jpm_swap` | No security master. `SEDOL` and `CUSIP` occur as columns on other reports and are named as aliases. |
| Counterparty | `Counterparty` | `custodian` on the blotter and the general position report; `counterparty` on `enfusion_activity_swap_blotter_report` | No counterparty master. |
| RiskMeasure | `RiskMeasure` | `book_dv01`, `native_dv01`, and `daily_total_contribution_to_var_this` on `enfusion_position_report_tul_rt_active`; `book_dv01` also on `enfusion_position_report_tul_rj_v2` | No risk-measure fact table. Initial margin and variation margin stay on their own metric terms. |
| Limit | `Limit` | `overdraft_limit` on `broker_balance_report_dbs` | No position limit, risk limit, or limit master. That balance report has no fund, strategy, book, or PM column. |

`GET /api/terms?query=Position` returns `Position` together with the broker
position terms (`Broker position`, `Broker swap position`, and the other
position-named terms).

## Aliases

Aliases are written on the Term and ColumnAttribute descriptions as
`Also called:`.

- Fund: `fund_code`, `fund`
- Strategy: `strategy_code`, `strategy_external_id`
- PM: `portfolio manager`
- Trade: `enfusion_trade_id`
- Instrument: `ISIN`, `RIC`, `BBG ticker`, `SEDOL`, `CUSIP`. BBG ticker is the column `bbg_symbol` or `bloomberg_code`.
- Counterparty: `PB`, `prime broker`, `custodian`. Prime-broker short names recorded on the term are `BNPP`, `JPM`, and `SCB`. `BNP` means `BNPP`. The empty tables do not confirm those strings as stored codes.
- RiskMeasure: `DV01`, `VaR`

`term.synonyms` is null on these terms. `PATCH /api/terms/{term_id}` and the
model YAML document have no synonyms field, and the term page does not edit
that list. Alias text is therefore on the description. A model export does
not carry `term.synonyms` either.

## Join paths

There is no catalog foreign key between these tables. A path exists when two
terms represent the same table, or when one term's column attribute sits on
a table the other term represents. `GET /api/exploration/terms/{term_id}/path/{other_term_id}`
on this instance:

| Path | Hops | Relationships | Why |
| --- | --- | --- | --- |
| Fund → Strategy | 2 | `REPRESENTS`, `REPRESENTS` | Both represent `enfusion_position_report_eod`. |
| Strategy → Book | 2 | `REPRESENTS`, `REPRESENTS` | Both represent the EOD report and the PM map. |
| Book → PM | 2 | `REPRESENTS`, `REPRESENTS` | Both represent `enfusion_pm_dict`. |
| Position → Trade | 4 | four `REPRESENTS` | Position and Book share a position report; Book and Trade share the blotter. |
| Position → Instrument | 2 | `REPRESENTS`, `REPRESENTS` | Both represent `enfusion_position_report_general`. |
| Trade → Counterparty | 2 | `REPRESENTS`, `REPRESENTS` | Both represent the activity blotter. |
| Position → RiskMeasure | 2 | `REPRESENTS`, `REPRESENTS` | Both represent `enfusion_position_report_tul_rt_active`. |
| Fund → Limit | 0 | none | `broker_balance_report_dbs` does not carry a fund column. This path is not approved. |

`GET /api/exploration/semantic-graph?database_id=333ba929-578e-4041-8485-325b4f20a5a6`
returned 56 nodes and 115 links, including every spine term above. The
uncoped graph is capped and still returns HTTP 200.

Fanout, from the grain rather than from row counts:

- One fund, strategy, book, PM, or instrument has many position rows and many trades.
- Joining a position report to the blotter on `book_id` or `book_name` multiplies rows. `book_id` is shared by the PM map, the general position report, and the blotter. The EOD report can only meet the blotter on `book_name`.
- Adding two position reports together double-counts the same holding.
- `strategy` is a label, not a key that is unique inside one fund.
- Instrument identifiers (`isin`, `ric`, `ticker`, `bbg_symbol`) are alternate keys on a row, not one unique key.
- Limit does not join to the spine.

No semantic FK was added. A hub FK from every `strategy` or `fund_name`
column to one attribute would connect unrelated broker reports. The catalog
has no declared foreign key to justify that.

## Zone

Zone `Fund spine` (`b49b73f9-2d67-4a76-820a-5d2f1d711304`) contains:

- `enfusion_position_report_eod`
- `enfusion_position_report_general`
- `enfusion_activity_blotter_report`
- `enfusion_pm_dict`
- `enfusion_position_report_tul_rt_active`
- `broker_balance_report_dbs`

Model export writes `zones: []`. The zone is not in the YAML round-trip.

## Receipt

Scoped export of database `333ba929-578e-4041-8485-325b4f20a5a6` after the
import, SHA-256
`05d654caefd680e42e7eaeb2036b727a1205718a592cfc281631c19fdbd265b2`.

Re-importing that export with `replace=true` and `embed=false` returned
HTTP 200 and `conflicts: []` (56 terms and 138 column attributes skipped,
nothing created). The following export has the same SHA-256.

The spine import itself created 10 terms and 34 column attributes and left
the previous 46 terms and 104 column attributes in place. `conflicts` was
empty. `embed` was false, so this pass did not call the embedding endpoint.
