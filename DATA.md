# Data, provenance and audit

## Frozen records

| Before | Git commit | Contents |
|---|---|---|
| Evaluation | [c96d130](https://github.com/nazeeh111/Beyond-Backtest-Alpha/commit/c96d130) | Engine, simulator, scorer, seed schedule, proposals, endpoint and protocol |
| Transfer and historical diagnostics | [6fa8580](https://github.com/nazeeh111/Beyond-Backtest-Alpha/commit/6fa8580) | Fitted rule, tape commitments, candidate rival predictions |
| Transfer and historical scoring | [05376c0](https://github.com/nazeeh111/Beyond-Backtest-Alpha/commit/05376c0) | Selected IDs, predicted net profit after research costs, dispersion, actions and prospective plan |
| Analysis | [1c44574](https://github.com/nazeeh111/Beyond-Backtest-Alpha/commit/1c44574) | Outcomes, inference, figure and verdict table |

Use `git show -s --format=%cI SHA` for timestamps. Each split ran in prior, plan and score order. Development was local during fitting. The subsequent transfers had separate pushed commitments. Hashes make retrospective changes detectable against these commits. Source and seeds are open. Selectors cannot see labels through their interface, but anyone reading the generator could inspect the paths.

The prior array for each initial ID gives predicted profit under persistence, negative fee and slippage drag under decay, and a heuristic half width. The joint stress rival was qualitative. Plan forecasts deduct charged credits and retain the width in price units. The score files give the SHA-256 digests of input tapes and raw ledger bytes. Historical evidence keeps aggregate forecasts and commitments only. Research credits are virtual costs. Startup, training and worker inference are outside this opportunity cost model.

## Proposal log

All five native calls used separate contexts, GPT-6.3 Astra, a common feature menu, no tools and no market observations. The request asked for robust four-event directional net edge after crossing costs on unidentified markets, with IDs in priority order. No calls failed. No model credentials or private transcripts are needed.

| Role | Returned IDs |
|---|---|
| Solo | 32 31 42 41 2 12 52 −22 |
| Independent A | 32 42 1 52 |
| Independent B | 32 41 2 51 |
| Collaborator A | 32 41 2 |
| Collaborator B | 12 −20 −51 |

The pool interleaves A and B. Both 32 attempts cost a slot. For collaboration, A sent its IDs and advised covering trade-only signals and short-term reversals to diversify momentum picks. Sending costs the fourth slot. Receiving costs one expansion slot. Evaluations can share cached fills while accounting charges every attempt. On a failed engine run the experiment stops for repair. Both candidate orders span the same search set for each Astra source, so the tuning criterion cannot distinguish the orders. The first wins ties.

## Event and strategy formats

Input is headerless integer CSV in increasing time order. Columns are time, bid, ask, bid size, ask size, signed execution size. Buyer-initiated volume is positive. Prices use 10,000 units per USD. A tape must contain a positive multiple of eight events. The Rust library parses complete windows and panics on malformed data. Use validated inputs.

The absolute ID has a tens digit selecting depth imbalance, signed trade, truncated mid change, sum of their signs, imbalance plus trade, or trade plus mid change (0 through 5). The units digit 0 through 2 sets minimum magnitude 1 through 3. Negative IDs reverse direction. Zero cannot be reversed. 99 stays flat. Adding 100 to magnitude activates the deterministic timestamp sign mask. This mask is shared across synthetic paths and is a limited size-matched control.

Each I row identifies a strategy. F rows contain window index, event time, signed quantity, execution price, fee, post-fill cash and inventory. S rows give net profit, maximum liquidation drawdown and explicit fees plus slippage. The independent Python check compares every field, including all intermediate marks used in drawdown calculation via their resulting maximum. See [Rust](src/lib.rs) and [independent reconstruction](study/engine.py).

| Mode | Change from base |
|---|---|
| delay | Enter event four with the original exit |
| spread | Worsen both sides by 100 units |
| fee | Add 100 units per share per side |
| partial | Cap at one share |
| queue | Remove two shares from entry capacity |
| impact | Move price against the trade by 60 units times quantity |
| joint | Combine all six changes |

Displayed size caps entry on both sides. Any exit shortfall adds 100 units per missing share to the exit price penalty. There is no depth reconstruction beyond the best quote, exchange queue model, financing, borrow constraint or feedback from simulated orders.

## Historical recipe

Use only data you may lawfully process. The study used the five-level 21 June 2012 AMZN [LOBSTER sample](https://php.lobsterdata.com/info/DataStructure.php) from [this pinned directory](https://github.com/me-kethanchalla/Stochastic-Model-for-Limit-Order-Book-Dynamics/tree/ed40c08ca666bc8fdcfcc4b5cd829467d1b2626c/5_EDA_on_lobster_LOB). Keep both raw files outside Git. Copy the two AMZN files ending in message_5.csv and orderbook_5.csv to a private directory under the names message.csv and orderbook.csv. Run

```sh
DATA=/absolute/path/to/private/directory RUN=scratch/with-history bash reproduce.sh
RUN=scratch/with-history python3 study/trace.py history00 solo max fixed
```

[The importer](study/tapes.py) verifies both file hashes, aligns 155,935 message/snapshot pairs, groups simultaneous events, retains the last valid group-end top quote and sums aggressor-signed executions of types 4 and 5. It takes the first 1,168 eligible timestamps at or after noon exchange time. Timestamps are nanoseconds since midnight. The three blocks each have 384 events and two gaps each have eight. Historical traces stay private. Reproducing them offline requires the two local files.

## Unfinished forward check

The target is the first eligible full session after 31 December 2026. Preserve the source and independently attest the symbol, date and completeness. Normalize as above and supply the first 384 eligible noon timestamps to `python3 study/forward.py YYYY-MM-DD tape.csv` with the installed bba on PATH and the full Git history. The helper checks the dated plan and writes only once under scratch/forward. It cannot authenticate a feed or determine the exchange calendar. It is untested on future observations. Nothing is scheduled or submitted.

## Verification scope

The published analysis reuses all development and transfer paths. Bootstrap resampling preserves every pool and selector on a path and fixes class counts. A secondary sign test treats path-level contrasts as symmetric under the null. The untouched cash interval and rival forecast errors in [checks.json](evidence/checks.json) are exploratory. No model replications enter those intervals.

A fresh same-family reviewer reproduced the allocation and means independently from the pinned implementation. The review found no direct score input to selection. It identified the order-invariant Astra presets, the common control mask, and the need for dated commitments. These limits are disclosed above. It did not independently review historical data or the inferential script.
