use std::{
    env, fs,
    io::{self, Write},
};
fn main() -> io::Result<()> {
    let args: Vec<_> = env::args().collect();
    if args.len() < 4 {
        eprintln!("usage: bba TAPE.csv base|delay|spread|fee|queue|partial|impact|joint ID ...");
        std::process::exit(2)
    }
    let tape = bba::parse(&fs::read_to_string(&args[1])?);
    let mut w = io::BufWriter::new(io::stdout().lock());
    for id in &args[3..] {
        writeln!(w, "I,{id}")?;
        bba::replay(&tape, id.parse().expect("strategy id"), &args[2], &mut w)?;
    }
    w.flush()
}
