// Tiny runner for the story: cancellable, with fast-forward handled by engine time.
export class Cancelled extends Error {}
export const pick = a => a[Math.floor(Math.random() * a.length)];
export const shuffle = a => a.map(v => [Math.random(), v]).sort((x, y) => x[0] - y[0]).map(x => x[1]);
