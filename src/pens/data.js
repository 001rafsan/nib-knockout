// Pen catalogue. Pure data: no DOM, no three.js, no physics engine.
// Geometry convention: the pen lies along X, writing tip (or cap end) towards +X, x = 0 is the middle of its length.
// `com` is the centre of mass measured from that middle. `segs` are collision capsules [x0, x1, r] (outer extents),
// `clip` is a collision capsule on the +Y side: [x0, x1, top (distance of its top from the axis), width].
// weight / power / control / grip are display stats 0..1. maxSpeed (m/s) is the launch speed of a full-power centre flick.

const pen = o => ({ restitution: 0.91, ...o });

export const PENS = [
  pen({
    id: 'neelam', sound: 'plastic', name: 'Neela Fine', tagline: 'Five taka of pure speed.', blurb: 'The clear one that everybody lost by Friday.',
    color: '#1d4fc4', unlockLevel: 1, massKg: 0.007, length: 0.146, radius: 0.0044, friction: 0.31, restitution: 0.95, maxSpeed: 3.16,
    weight: 0.2, power: 0.98, control: 0.52, grip: 0.78, com: 0.006,
    segs: [[-0.073, 0.022, 0.0038], [0.014, 0.073, 0.0044]], clip: [0.020, 0.056, 0.0071, 0.0030],
  }),
  pen({
    id: 'vidya', sound: 'plastic', name: 'Bidya 108', tagline: 'White barrel, blue cap, first bench.', blurb: 'Topper energy. Goes exactly where you point it.',
    color: '#1746a2', unlockLevel: 1, massKg: 0.009, length: 0.149, radius: 0.0048, friction: 0.3, restitution: 0.92, maxSpeed: 2.56,
    weight: 0.27, power: 0.8, control: 0.86, grip: 0.74, com: 0.007,
    segs: [[-0.0745, 0.020, 0.0041], [0.012, 0.0745, 0.0048]], clip: [0.018, 0.058, 0.0076, 0.0032],
  }),
  pen({
    id: 'jhakaas', sound: 'plastic', name: 'Jhakkas Gel', tagline: 'Chunky, grippy, hard to shift.', blurb: 'A rubber grip that holds the desk like a rumour.',
    color: '#0f8a6d', unlockLevel: 1, massKg: 0.013, length: 0.148, radius: 0.0060, friction: 0.36, restitution: 0.82, maxSpeed: 2.07,
    weight: 0.42, power: 0.68, control: 0.6, grip: 0.96, com: 0.004,
    segs: [[-0.074, 0.030, 0.0056], [0.018, 0.074, 0.0060]], clip: [-0.066, -0.028, 0.0090, 0.0040],
  }),
  pen({
    id: 'khatak', sound: 'plastic', name: 'Khotash Click', tagline: 'Click. Click. Click. Detention.', blurb: 'The all-rounder with the most annoying sound in school.',
    color: '#d6342b', unlockLevel: 1, massKg: 0.011, length: 0.142, radius: 0.0053, friction: 0.29, restitution: 0.90, maxSpeed: 2.32,
    weight: 0.35, power: 0.73, control: 0.7, grip: 0.7, com: 0.002,
    segs: [[-0.071, -0.050, 0.0026], [-0.060, 0.050, 0.0052], [0.036, 0.071, 0.0036]], clip: [-0.057, -0.018, 0.0086, 0.0038],
  }),
  pen({
    id: 'teer', sound: 'metal', name: 'Teer Steel', tagline: 'Slim, straight, surgical.', blurb: 'Teer means arrow. Nobody asks why twice.',
    color: '#b9c0c8', unlockLevel: 2, massKg: 0.016, length: 0.139, radius: 0.0042, friction: 0.2, restitution: 0.95, maxSpeed: 1.74,
    weight: 0.53, power: 0.54, control: 0.96, grip: 0.34, com: 0.003,
    segs: [[-0.0695, 0.058, 0.0042], [0.044, 0.0695, 0.0028]], clip: [-0.062, -0.022, 0.0068, 0.0030],
  }),
  pen({
    id: 'chaturang', sound: 'plastic', name: 'Chaturang 4', tagline: 'Four colours, one big attitude.', blurb: 'Fat, friendly and full of springs.',
    color: '#2a8fd0', unlockLevel: 2, massKg: 0.019, length: 0.144, radius: 0.0065, friction: 0.235, restitution: 0.84, maxSpeed: 1.53,
    weight: 0.63, power: 0.46, control: 0.42, grip: 0.48, com: -0.004,
    segs: [[-0.072, 0.052, 0.0065], [0.036, 0.072, 0.0044]], clip: [-0.058, -0.020, 0.0096, 0.0046],
  }),
  pen({
    id: 'rajwada', sound: 'metal', name: 'Rajbari Brass', tagline: 'Thirty grams of inheritance.', blurb: 'Grandfather signed land papers with it. Slow, and very hard to argue with.',
    color: '#c9983a', unlockLevel: 3, massKg: 0.03, length: 0.140, radius: 0.0060, friction: 0.135, restitution: 0.86, maxSpeed: 1.03,
    weight: 1, power: 0.28, control: 0.5, grip: 0.14, com: -0.004,
    segs: [[-0.070, 0.008, 0.0060], [-0.004, 0.070, 0.0055]], clip: [-0.060, -0.018, 0.0090, 0.0036],
  }),
  pen({
    id: 'amavas', sound: 'metal', name: 'Amabasya No. 12', tagline: 'The night has no moon and no mercy.', blurb: 'Matte black fountain pen, gold nib. Only one was ever seen in class.',
    color: '#17181b', unlockLevel: 3, massKg: 0.021, length: 0.150, radius: 0.0063, friction: 0.19, restitution: 0.89, maxSpeed: 1.41,
    weight: 0.72, power: 0.42, control: 0.78, grip: 0.3, com: -0.010,
    segs: [[-0.075, -0.010, 0.0063], [-0.020, 0.036, 0.0057], [0.026, 0.075, 0.0036]], clip: [-0.066, -0.024, 0.0092, 0.0034],
  }),
];

export const PEN_BY_ID = Object.fromEntries(PENS.map(p => [p.id, p]));

/** Moments of inertia (kg m^2) about the centre of mass: [axial, transverse]. */
export function inertia(p) {
  const { massKg: m, length: L, radius: r, com } = p;
  return [0.62 * m * r * r, m * (L * L / 12 * 0.92 + 0.35 * com * com + r * r / 4)];
}
