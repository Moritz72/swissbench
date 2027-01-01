//! Usage: bragd-adapter INPUT OUTPUT. Exit code 1 means that no legal pairing exists.
use pairing::{Colour, Error, Player, Round, Settings, dutch, trf};
use std::{env, fs, process};

fn main() {
    let args: Vec<String> = env::args().collect();
    let text = fs::read_to_string(&args[1]).expect("unreadable input");
    let t = trf::parse(&text).expect("invalid TRF");
    // The parser does not know the TRF26 records.
    let record = |code: &str| text.lines().find_map(|line| line.strip_prefix(code)).map(str::trim);
    let settings = Settings {
        rounds: t.rounds.or_else(|| record("142").and_then(|v| v.parse().ok())).expect("no number of rounds"),
        win: 2,
        loss: 0,
        initial_colour: t.initial_colour.unwrap_or(match record("152") {
            Some("B") => Colour::Black,
            _ => Colour::White,
        }),
        baku: None,
    };
    let players: Vec<Player> = t
        .players
        .iter()
        .map(|p| Player {
            tpn: p.start_rank,
            history: p
                .rounds
                .iter()
                .map(|g| {
                    let points = match g.result {
                        '1' | '+' | 'W' | 'F' | 'U' => 2,
                        '=' | 'D' | 'H' => 1,
                        _ => 0,
                    };
                    match (g.result, g.opponent, g.colour) {
                        ('+' | '-', Some(opponent), _) => Round::Forfeit { opponent, points },
                        ('U', ..) => Round::PairingBye { points },
                        (_, Some(opponent), Some(colour)) => Round::Played { opponent, colour, points },
                        _ => Round::Absent { points },
                    }
                })
                .collect(),
        })
        .collect();
    let present: Vec<u32> = players.iter().map(|p| p.tpn).collect();

    let pairing = match dutch::pair(&settings, &players, &present) {
        Ok(pairing) => pairing,
        Err(Error::NoLegalPairing) => process::exit(1),
        Err(error) => {
            eprintln!("{error:?}");
            process::exit(2)
        }
    };
    let mut lines: Vec<String> = pairing.boards.iter().map(|b| format!("{} {}", b.white, b.black)).collect();
    lines.extend(pairing.bye.map(|bye| format!("{bye} 0")));
    fs::write(&args[2], format!("{}\n{}\n", lines.len(), lines.join("\n"))).expect("unwritable output");
}
