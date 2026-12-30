import type { Replay } from '../../replay-loader.mjs';

declare const __HK_REPLAY__: Replay;
export const replay = __HK_REPLAY__;

export const policies = ['Fixed · routine', 'Fixed · selective', 'Top-up · routine', 'Top-up · selective'];

export function compareOffers(district = -1, hour = -1) {
  const totals = policies.map((name) => ({
    name, directions: new Set<number>(), hours: 0, reviews: 0, cents: 0,
  }));
  const eligible = new Set<number>();
  let count = 0;
  for (const [id, d, h, fixed, fixedReview, topUp, topUpReview] of replay.offers) {
    if ((district >= 0 && district !== d) || (hour >= 0 && hour !== h)) continue;
    eligible.add(id);
    count++;
    // A selective policy tries the routine offer first, then expedited review if needed.
    [fixed, fixed + fixedReview, topUp, topUp + topUpReview].forEach((amount, i) => {
      if (amount === 0) return;
      const result = totals[i];
      result.directions.add(id);
      result.hours++;
      result.cents += amount;
      if ((i === 1 && fixedReview) || (i === 3 && topUpReview)) result.reviews++;
    });
  }
  return { count, directions: eligible.size, totals: totals.map((t) => ({ ...t, directions: t.directions.size })) };
}
