//! The adapter side of the protocol of WorkerEngineWrapper. The TRF parser of the
//! library lacks some TRF26 records, so the parsed tournament of the request is used.
use pairing::{Colour, Error, Player, Round, Settings, dutch};
use serde::Deserialize;
use serde_json::{Value, json};
use std::io::{self, BufRead, Write};

#[derive(Deserialize)]
struct Request {
    total_rounds: u32,
    initial_color: Color,
    absent: Vec<u32>,
    players: Vec<PlayerEntry>,
}

#[derive(Deserialize)]
struct PlayerEntry {
    number: u32,
    rounds: Vec<RoundEntry>,
}

#[derive(Deserialize)]
struct RoundEntry {
    opponent: u32,
    color: Option<Color>,
    result: Option<String>,
    points: f32,
}

#[derive(Clone, Copy, Deserialize)]
enum Color {
    #[serde(rename = "w")]
    White,
    #[serde(rename = "b")]
    Black,
}

fn to_colour(color: Color) -> Colour {
    match color {
        Color::White => Colour::White,
        Color::Black => Colour::Black,
    }
}

fn to_round(entry: &RoundEntry) -> Round {
    // The library counts in half points.
    let points = (2.0 * entry.points) as u32;
    let opponent = entry.opponent;

    match (entry.result.as_deref(), entry.color) {
        (Some("+" | "-"), _) if opponent != 0 => Round::Forfeit { opponent, points },
        (Some("U"), _) => Round::PairingBye { points },
        (_, Some(color)) if opponent != 0 => Round::Played {
            opponent,
            colour: to_colour(color),
            points,
        },
        _ => Round::Absent { points },
    }
}

fn get_pairs(request: Request) -> Result<Vec<(u32, u32)>, Error> {
    let settings = Settings {
        rounds: request.total_rounds,
        win: 2,
        loss: 0,
        initial_colour: to_colour(request.initial_color),
        baku: None,
    };
    let present: Vec<u32> = request
        .players
        .iter()
        .map(|player| player.number)
        .filter(|number| !request.absent.contains(number))
        .collect();
    let players: Vec<Player> = request
        .players
        .iter()
        .map(|player| Player {
            tpn: player.number,
            history: player.rounds.iter().map(to_round).collect(),
        })
        .collect();

    let pairing = match dutch::pair(&settings, &players, &present) {
        Ok(pairing) => pairing,
        Err(Error::NoLegalPairing) => return Ok(Vec::new()),
        Err(error) => return Err(error),
    };
    let mut pairs: Vec<(u32, u32)> = pairing.boards.iter().map(|board| (board.white, board.black)).collect();
    pairs.extend(pairing.bye.map(|bye| (bye, 0)));
    Ok(pairs)
}

fn get_reply(line: &str) -> Value {
    let request: Request = match serde_json::from_str(line) {
        Ok(request) => request,
        Err(error) => return json!({ "error": error.to_string() }),
    };
    match get_pairs(request) {
        Ok(pairs) => json!({ "result": pairs }),
        Err(error) => json!({ "error": format!("{error:?}") }),
    }
}

fn main() -> io::Result<()> {
    let mut stdout = io::stdout();

    for line in io::stdin().lock().lines() {
        writeln!(stdout, "{}", get_reply(&line?))?;
        stdout.flush()?;
    }
    Ok(())
}
