import { pairNextRound } from '@openpairings/gridswiss';

import { serve } from '../serve.mjs';

const COLORS = { w: 'white', b: 'black' };
const BYE_KINDS = { U: 'pairing-allocated', H: 'half-point', Z: 'zero-point' };
const PLAYED_RESULTS = {
  1: 'white-win',
  W: 'white-win',
  0: 'black-win',
  L: 'black-win',
  '=': 'draw',
  D: 'draw',
};

function getResult({ white_result: whiteResult, black_result: blackResult }) {
  if (whiteResult in PLAYED_RESULTS) return PLAYED_RESULTS[whiteResult];
  if (whiteResult === '+') return 'black-forfeit';
  if (blackResult === '+') return 'white-forfeit';
  return null; // The library has no double forfeit.
}

function toRound({ games, byes }, index) {
  return {
    round: index + 1,
    games: games
      .filter((game) => getResult(game) !== null) // Double forfeits are left out.
      .map((game) => ({
        white: String(game.white),
        black: String(game.black),
        result: getResult(game),
      })),
    byes: byes.map(({ player, result }) => ({ player: String(player), kind: BYE_KINDS[result] })),
  };
}

await serve((request) => {
  const tournament = {
    expectedRounds: request.total_rounds,
    initialColor: COLORS[request.initial_color],
    players: request.players.map((p) => ({
      id: String(p.number),
      pairingNumber: p.number,
      rating: p.rating,
    })),
    rounds: request.completed_rounds.map(toRound),
    forbiddenPairs: request.forbidden_pairs.map((pair) => ({ players: pair.map(String) })),
  };

  return pairNextRound(request.method, tournament).pairings.map((pairing) => [
    pairing.whitePairingNumber,
    pairing.blackPairingNumber ?? 0,
  ]);
});
