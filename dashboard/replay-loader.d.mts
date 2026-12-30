export interface Replay {
  districts: string[];
  hours: string[];
  offers: [direction: number, district: number, hour: number, fixed: number, fixedReview: number, topUp: number, topUpReview: number][];
}
export function loadReplay(): Replay;
