import * as burstein from '@echecs/swiss/burstein';
import * as dubov from '@echecs/swiss/dubov';
import * as dutch from '@echecs/swiss/dutch';

import { serve } from '../serve.mjs';

const SYSTEMS = { burstein, dubov, dutch };
const BYE_KINDS = { U: 'pairing', F: 'full', H: 'half', Z: 'zero' };
const PLAYED_RESULTS = { 1: 'white', W: 'white', 0: 'black', L: 'black', '=': 'draw', D: 'draw' };

function toGame({ white, black, white_result: whiteResult, black_result: blackResult }) {
  const game = { white: String(white), black: String(black) };

  if (whiteResult in PLAYED_RESULTS) return { ...game, result: PLAYED_RESULTS[whiteResult] };
  if (whiteResult === '+') return { ...game, result: 'white', forfeit: 'black' };
  if (blackResult === '+') return { ...game, result: 'black', forfeit: 'white' };
  return { ...game, result: 'none', forfeit: 'both' };
}

function toBye({ player, result }) {
  return { player: String(player), kind: BYE_KINDS[result] };
}

// The library has no setting for the initial colour.
await serve((request) => {
  const players = request.players.map((p) => ({ id: String(p.number), rating: p.rating }));
  const rounds = request.completed_rounds.map((round) => ({
    games: round.games.map(toGame),
    byes: round.byes.map(toBye),
  }));
  const options = { expectedRounds: request.total_rounds };
  const { games, byes } = SYSTEMS[request.method].pair(players, rounds, options);

  return [
    ...games.map((game) => [Number(game.white), Number(game.black)]),
    ...byes.map((bye) => [Number(bye.player), 0]),
  ];
});
