//! Integer-price paper replay. Each disjoint window has its own warmup and exit.
use std::io::{self, Write};
pub const CAPITAL: i64 = 100_000_000; // USD 10,000 at 1e-4 USD per unit
#[derive(Clone, Copy, Debug)]
pub struct Tick {
    pub time: i64,
    pub bid: i64,
    pub ask: i64,
    pub bids: i64,
    pub asks: i64,
    pub trade: i64,
}

pub fn parse(data: &str) -> Vec<Tick> {
    let mut last = -1;
    data.lines()
        .map(|s| {
            let v: Vec<i64> = s
                .split(',')
                .map(|x| x.parse().expect("integer column"))
                .collect();
            let &[time, bid, ask, bids, asks, trade] = v.as_slice() else {
                panic!("six columns required")
            };
            assert!(
                time > last
                    && bid > 0
                    && bid < ask
                    && ask < CAPITAL / 4
                    && (1..CAPITAL).contains(&bids)
                    && (1..CAPITAL).contains(&asks)
                    && (-CAPITAL..CAPITAL).contains(&trade)
            );
            last = time;
            Tick {
                time,
                bid,
                ask,
                bids,
                asks,
                trade,
            }
        })
        .collect()
}

pub fn signal(id: i64, old: Tick, x: Tick) -> i64 {
    if id == 99 {
        return 0;
    }
    let key = id.abs();
    assert!(key / 10 <= 5 && key % 10 <= 2);
    let a = x.bids - x.asks;
    let b = x.trade;
    let c = (x.bid + x.ask - old.bid - old.ask) / 2;
    let z = [a, b, c, a.signum() + b.signum() + c.signum(), a + b, b + c][(key / 10) as usize];
    if z.abs() <= key % 10 {
        0
    } else if id < 0 {
        -z.signum()
    } else {
        z.signum()
    }
}

/// Eight rows per decision. Entry crosses after one event and exits four events
/// later. Under stress only the entry moves. Residual exit walks a punitive level.
pub fn replay(tape: &[Tick], id: i64, stress: &str, w: &mut impl Write) -> io::Result<()> {
    assert!(!tape.is_empty() && tape.len() % 8 == 0);
    let mut cash = CAPITAL;
    let mut inventory = 0;
    let mut peak = cash;
    let mut dd = 0;
    let mut costs = 0;
    let (delay, half, fee, queue, cap, impact) = match stress {
        "base" => (1, 0, 10, 0, 3, 0),
        "delay" => (2, 0, 10, 0, 3, 0),
        "spread" => (1, 100, 10, 0, 3, 0),
        "fee" => (1, 0, 110, 0, 3, 0),
        "queue" => (1, 0, 10, 2, 3, 0),
        "partial" => (1, 0, 10, 0, 1, 0),
        "impact" => (1, 0, 10, 0, 3, 60),
        "joint" => (2, 100, 110, 2, 1, 60),
        _ => panic!("unknown stress"),
    };
    for (i, t) in tape.chunks_exact(8).enumerate() {
        let mut d = signal(id % 100, t[0], t[1]);
        // Randomized sign control preserves signal occurrences.
        if id.abs() >= 100 && (t[1].time.wrapping_mul(6364136223846793005) < 0) {
            d = -d;
        }
        let start = 1 + delay;
        let entry = t[start];
        let qty = (entry.asks.min(entry.bids) - queue).clamp(0, cap);
        if d == 0 || qty == 0 || cash < CAPITAL / 2 {
            continue;
        }
        for (j, x) in t.iter().enumerate().take(7).skip(start) {
            if j == start || j == 6 {
                let side = if j == start { d } else { -d };
                let (quote, size) = if side > 0 {
                    (x.ask, x.asks)
                } else {
                    (x.bid, x.bids)
                };
                let slip = half + impact * qty + 100 * (qty - size).max(0);
                let px = quote + side * slip;
                assert!(px > 0);
                let delta = side * qty;
                inventory += delta;
                cash -= px * delta + fee * qty;
                costs += qty * (fee + slip);
                writeln!(
                    w,
                    "F,{i},{},{delta},{px},{},{cash},{inventory}",
                    x.time,
                    fee * qty
                )?;
            }
            let equity = cash + inventory * if inventory > 0 { x.bid } else { x.ask };
            peak = peak.max(equity);
            dd = dd.max(peak - equity);
        }
        assert_eq!(inventory, 0);
    }
    writeln!(w, "S,{},{dd},{costs}", cash - CAPITAL)
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn round_trip() {
        let s = (0..8)
            .map(|i| format!("{i},1000,1100,5,2,1\n"))
            .collect::<String>();
        let mut w = Vec::new();
        replay(&parse(&s), 0, "base", &mut w).unwrap();
        assert_eq!(
            String::from_utf8(w).unwrap(),
            "F,0,2,2,1100,20,99997780,2\nF,0,6,-2,1000,20,99999760,0\nS,-240,240,40\n"
        );
    }
    #[test]
    #[should_panic]
    fn rejects_reordered() {
        parse("2,1,2,3,4,1\n1,1,2,3,4,1");
    }
    #[test]
    #[should_panic]
    fn rejects_truncated() {
        replay(&parse("2,1,2,3,4,1"), 0, "base", &mut Vec::new()).unwrap();
    }
}
