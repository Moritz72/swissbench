import * as burstein from '@echecs/swiss/burstein';
import * as dubov from '@echecs/swiss/dubov';
import * as dutch from '@echecs/swiss/dutch';

import { forEachResult, serve } from '../serve.mjs';

const SYSTEMS = { burstein, dubov, dutch };
const BYES = { U: 'pairing', F: 'full', H: 'half', Z: 'zero' };

function toGame(white, black, own, other) {
  const game = { white, black };
  if ('1W'.includes(own)) return { ...game, result: 'white' };
  if ('0L'.includes(own)) return { ...game, result: 'black' };
  if ('=D'.includes(own)) return { ...game, result: 'draw' };
  if (own === '+') return { ...game, result: 'white', forfeit: 'black' };
  if (other === '+') return { ...game, result: 'black', forfeit: 'white' };
  return { ...game, result: 'none', forfeit: 'both' };
}

// The library has no setting for the initial colour.
await serve(({ method, rounds, absent, players }) => {
  if (absent.length) throw new Error('Requested byes are not supported');
  const count = Math.max(0, ...players.map((p) => p.history.length));
  const history = Array.from({ length: count }, (_, i) => {
    const round = { games: [], byes: [] };
    forEachResult(
      players,
      i,
      (...game) => round.games.push(toGame(...game)),
      (player, result) => round.byes.push({ player, kind: BYES[result] }),
    );
    return round;
  });
  const entrants = players.map((p) => ({ id: String(p.number), rating: p.rating }));
  const { games, byes } = SYSTEMS[method].pair(entrants, history, { expectedRounds: rounds });
  return [
    ...games.map((g) => [Number(g.white), Number(g.black)]),
    ...byes.map((b) => [Number(b.player), 0]),
  ];
});
