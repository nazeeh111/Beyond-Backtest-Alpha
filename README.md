# Beyond Backtest Alpha

**When should a researcher stop searching?** This Rust workbench forks a paper trading history into four choices. Expand the candidate pool, challenge the leader, commit it or stay in cash. The Python study runner replays the same future for every choice and checks every execution against a second implementation.

[Read the paper](paper/main.pdf) · [LaTeX source bundle](paper/source.tar.gz) · [Frozen protocol](PROTOCOL.md) · [Verdicts](evidence/verdicts.csv) · [Data and audit guide](DATA.md)

No broker integration, order submission, network calls, API keys or live capital. The published experiment runs offline with frozen model outputs.

## What happened

Across 48 held-out synthetic paths the learned controller stopped in 330 of 480 decisions. It searched only when the training leader had positive risk-adjusted performance and traded at least 24 times in 48 windows.

| Decision | Mean utility per block, USD | False deployments / 360 negative cells |
|---|---:|---:|
| Never start | 0.000 | 0 |
| Stop after the initial screen | −0.040 | 0 |
| Commit the leader | −0.425 | 360 |
| Challenge with joint stress | −0.010 | 0 |
| Search further, the development winner | −0.655 | 360 |
| Learned allocation | +0.096 | 65 |

The learned advantage over fixed search was **$0.751** with a path bootstrap 95% interval of **[$0.595, $0.907]**. Its exploratory interval against untouched cash included zero. All 65 false promotions involved signals that vanished. Only 39.3% of deployed outcomes fell in their forecast bands. Adding one event of latency turned mean utility negative. [Full breakdown](evidence/transfer.json)

The [historical check](evidence/history.json) covers one short AMZN segment. All learned decisions stayed in cash. **Prospective evaluation is unfinished.** These results do not establish a tradable edge.

## Run locally

Use stable Rust with Cargo lockfile v4 support, Python 3.11+ and Bash. No crates or pip packages are needed. From the repository root run

```sh
cargo test --offline --locked
cargo install --path . --offline --locked
bba evidence/example.csv base 42
bash reproduce.sh
RUN=scratch/reproduce python3 study/trace.py transfer03 solo max learned
```

The CLI alone needs only Rust. If Cargo's binary directory is outside PATH, use `cargo run --offline --locked -- evidence/example.csv base 42`. The reproduction script builds its own optimized binary unless BBA specifies an executable. It regenerates development and transfer data, checks the model and all sealed results, compares the paper figure and prints a trading verdict. Its outputs go in ignored scratch space. Each stage compares existing JSON checkpoints byte for byte. Use a fresh RUN directory for an independent rerun.

## Examine one decision

[The example ledger](evidence/example.fills) has 30 round trips. Net PnL is 38,510 price units after spreads and 4,740 units of fees and residual slippage. Subtract one quarter of the 7,620 drawdown and 800 units for eight attempts. The result is **$3.5805**. The fee and slippage figure is already in net PnL.

`study/trace.py` accepts a path such as transfer00 through transfer47, a pool (solo, pool, team, stat, evo), selector (max, guard) and policy (learned, fixed, search, challenge, commit, cash). The full rerun independently rebuilds fills, marked equity, fees, cash and inventory. The trace command then sums the selected signed fills and prints its charged slots.

## What the comparison controls

Five GPT-6.3 Astra calls produced a solo list, two independent lists and a pair linked by one message. Statistical and one-generation evolutionary screens each had two development presets. The [proposal record](DATA.md) preserves duplicates, ordering and coordination. Every fork receives the same horizon, risk constraints and four remaining research credits. The adaptive algorithms use training results during expansion. Astra supplied static proposals before observations and shares the downstream controller.

The experiment equalizes charged search opportunities. Physical compute, model tokens and end-to-end generation costs were unavailable. The results are conditional on one proposal batch per method. The randomized direction comparison uses one deterministic mask per synthetic block. The study has no independent holdout custodian.

## Paper

Run `pdflatex -halt-on-error main.tex` twice inside `paper/` or an empty directory containing the two extracted bundle files. The source has an anonymous byline, inline bibliography and a generated LaTeX figure. No shell escape is needed. Code and synthetic artifacts are under the [MIT license](LICENSE). External data retain their own terms.
