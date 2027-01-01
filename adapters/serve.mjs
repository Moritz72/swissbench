// One JSON request per line on stdin, one JSON reply per line on stdout.
import { createInterface } from 'node:readline';

export async function serve(getPairs) {
  for await (const line of createInterface({ input: process.stdin })) {
    let reply;
    try {
      reply = { result: getPairs(JSON.parse(line)) };
    } catch (error) {
      reply = { error: String(error) };
    }
    process.stdout.write(JSON.stringify(reply) + '\n');
  }
}

// Calls the callbacks for every bye and, once per game, for every game of the history.
export function forEachResult(players, index, onGame, onBye) {
  for (const { number, history } of players) {
    const [opponent, color, result] = history[index] ?? [];
    if (result === undefined) continue;
    if ('UFHZ'.includes(result)) onBye(String(number), result);
    else if (color === 'w') {
      const other = players.find((p) => p.number === opponent).history[index][2];
      onGame(String(number), String(opponent), result, other);
    }
  }
}
