# Beyond Backtest Alpha

A paper-only Rust replay engine and research allocation experiment. No broker, order routing, credentials or external dependencies.

Install with `cargo install --path . --locked --offline`. Run `bba tape.csv base 2 32 99`.
Each headerless row contains increasing time, bid, ask, bid depth, ask depth and signed trade size. Prices use ten-thousandths of a dollar. Use multiples of eight rows. The output gives strategy IDs, fills (window, time, signed quantity, execution price, fee, resulting cash and inventory) and summaries (PnL, maximum drawdown, explicit fees plus modeled slippage). ID 99 stays in cash.
