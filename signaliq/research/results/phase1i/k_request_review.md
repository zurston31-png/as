# Review of the K/GIS one-minute request (Phase 1h proposal). Not sent.

**Your point is right.** SIP 1-minute bars from Alpaca come from the same provider as the daily bar.
They can show whether the gap is in Alpaca's daily aggregation or already in the trades Alpaca
holds. They cannot show what actually traded on the exchanges.

## Revised reading of the possible answers

| Result for K (GIS control normal) | What it shows | What it does not show | Proposed status |
| --- | --- | --- | --- |
| Minute bars hold only the opening and closing prints | Alpaca's own trade record for K that day is incomplete, in both products | how many trades really happened | `confirmed (provider-internal)` |
| Minute bars hold about 20,000 trades | Alpaca's daily bar dropped trades that its minute data has | anything beyond Alpaca | `confirmed (provider-internal)`; the daily bar alone is wrong |
| Request fails, or GIS is also thin | nothing about K | | unchanged (`potential`) |

The same limit applies to evidence already recorded. All **503** `confirmed` rows in
`research/results/phase1f/confirmed_defects.tsv` are provider-internal:
- **499:** Alpaca's own later revision of 2021-04-19.
- **4:** Alpaca's own minute bars (AFL, SPGI, AJG and AME).

None is confirmed by an independent source. Independent evidence would come from another data
vendor or from consolidated-tape records. Neither is available or approved here.

## Is the request worth making?

- **For the universe: no.** No decision window contains 2018-03-26. The answer cannot change
  membership or the completeness result.
- **For the data-quality gate: a little.** It would move one alert from `potential` to
  `confirmed (provider-internal)`, and show whether isolated single-stock gaps exist in Alpaca's
  minute data too.
- **Recommendation:** do not send it just to close the item. If you want it, it is one request,
  run under the Phase 1h safeguards. Otherwise K stays `potential (likely defect)`, documented.

A more useful request, if you approve any, would close the two remaining thin completeness
margins with daily data (see `README.md`, section 2). It is also from the same provider.
