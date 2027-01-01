import { pairNextRound } from '@openpairings/gridswiss';

import { forEachResult, serve } from '../serve.mjs';

const BYES = { U: 'pairing-allocated', H: 'half-point', Z: 'zero-point' };

function outcome(own, other) {
  if ('1W'.includes(own)) return 'white-win';
  if ('0L'.includes(own)) return 'black-win';
  if ('=D'.includes(own)) return 'draw';
  if (own === '+') return 'black-forfeit';
  if (other === '+') return 'white-forfeit';
  return null; // The library has no double forfeit, so the game is left out.
}

await serve(({ method, rounds, initial_color: initialColor, absent, players }) => {
  if (absent.length) throw new Error('Requested byes are not supported');
  const count = Math.max(0, ...players.map((p) => p.history.length));
  const history = Array.from({ length: count }, (_, i) => {
    const round = { round: i + 1, games: [], byes: [] };
    forEachResult(
      players,
      i,
      (white, black, own, other) => {
        const result = outcome(own, other);
        if (result) round.games.push({ white, black, result });
      },
      (player, result) => round.byes.push({ player, kind: BYES[result] }),
    );
    return round;
  });
  const entrants = players.map((p) => ({
    id: String(p.number),
    pairingNumber: p.number,
    rating: p.rating,
  }));
  const tournament = { expectedRounds: rounds, initialColor, players: entrants, rounds: history };
  return pairNextRound(method, tournament).pairings.map((p) => [
    p.whitePairingNumber,
    p.blackPairingNumber ?? 0,
  ]);
});
