// Constant line art for the customiser. 48 x 48, currentColor ink on paper.
const head = '<path d="M14.6 22 C14 33 18.6 41 24 41 C29.4 41 34 33 33.4 22" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/><path d="M14.6 25.2 C11.8 24 11.9 29.4 15.2 30 M33.4 25.2 C36.2 24 36.1 29.4 32.8 30" fill="none" stroke="currentColor" stroke-width="1.3" stroke-linecap="round"/><path d="M19.4 27.2 h2.4 M26.2 27.2 h2.4 M22 35.2 q2 1.3 4 0" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/>';
const hair = d => head + `<path d="${d}" fill="currentColor"/>`;
const cutline = d => `<path d="${d}" fill="none" stroke="var(--paper)" stroke-width="1.1" stroke-linecap="round"/>`;
// Face shapes: only the outline changes, so the eye compares the jaw.
const faceArt = (d, y = 0) => `<path d="${d}" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/><path d="M18.6 ${21 + y} h3 M26.4 ${21 + y} h3 M24 ${23 + y} l-1 ${4} h1.8 M20.8 ${32 + y} q3.2 1.9 6.4 0" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/>`;
export const FACE = {
  oval: faceArt('M24 5 C32.4 5 36.4 11.6 36 20.4 C35.6 31.4 30.6 42 24 42 C17.4 42 12.4 31.4 12 20.4 C11.6 11.6 15.6 5 24 5Z'),
  square: faceArt('M24 6 C32.6 6 36.6 10 36.6 17 L36.2 31 C36 35.4 30.4 41 27 41 H21 C17.6 41 12 35.4 11.8 31 L11.4 17 C11.4 10 15.4 6 24 6Z'),
  round: faceArt('M24 7.4 C33.4 7.4 38.6 14.6 38.4 23.8 C38.2 33.8 32 40.4 24 40.4 C16 40.4 9.8 33.8 9.6 23.8 C9.4 14.6 14.6 7.4 24 7.4Z', .6),
  long: faceArt('M24 2.6 C31 2.6 34.4 8 34.2 16.6 L33.8 30.4 C33.4 39 29 45.4 24 45.4 C19 45.4 14.6 39 14.2 30.4 L13.8 16.6 C13.6 8 17 2.6 24 2.6Z', 1),
  sharp: faceArt('M24 5.4 C33 5.4 37.6 11 37 19.4 C36.6 25 34.4 29.6 31.4 33.4 L25.6 41.6 Q24 43.2 22.4 41.6 L16.6 33.4 C13.6 29.6 11.4 25 11 19.4 C10.4 11 15 5.4 24 5.4Z', -.4),
};
export const HAIR = {
  textured_crop: hair('M13.8 25 C12.4 17 13.6 11.4 18 9.6 L18.6 7.4 L21 9 L23 6.4 L25 8.8 L28.4 6.8 L29 9.4 L32 9.2 C35.6 12.4 35.8 18 34.2 25 L32.6 19.6 L30.2 21 L28.6 18.6 L26 20.6 L24 18.4 L21.6 20.8 L19.6 18.6 L17.4 21 L15.6 19.4Z') + cutline('M19.6 12.5 l1.4 3.4 M24.4 11.4 l.6 3.8 M29 12.6 l-.4 3.4'),
  curtains: hair('M24 10.2 C20 6.4 12.6 9.6 12 18 C11.7 22.4 12.6 26.6 14 28.6 C14.2 24.8 15.6 22.8 18.4 21 C21.6 19 23.6 15.6 24 11.6 C24.4 15.6 26.4 19 29.6 21 C32.4 22.8 33.8 24.8 34 28.6 C35.4 26.6 36.3 22.4 36 18 C35.4 9.6 28 6.4 24 10.2Z') + cutline('M20.4 11.6 C17.6 13.4 15.6 16.6 15 20.4 M27.6 11.6 C30.4 13.4 32.4 16.6 33 20.4'),
  side_part: hair('M14 26 C12.6 19 13 13.4 16.8 11 C21 6.4 31.4 6.6 34.4 12.6 C36.2 16.4 35.4 21.6 34 26 C33.6 22.4 33 20.4 31.6 18.6 C26 19.4 20.6 17.4 18 13.4 C17.8 17 16 19.2 15 20.6Z') + cutline('M20.8 11.6 C24.4 14.8 29 15.6 33 14.8'),
  messy_fringe: hair('M13.2 28 C10.8 19 11.6 11.6 16.8 9.6 L16.4 7 L20 8.4 L22.4 5.8 L24.6 8 L28.8 6 L29.4 8.8 L33 8.8 C37.4 13 37 21 34.8 28 L33.4 22.4 L31.6 25.4 L30 21.4 L27.6 25.6 L25.2 21.6 L22.6 25.8 L20.4 21.4 L17.8 25 L16.4 21.8Z') + cutline('M19 13 l1.8 5 M25 11.6 l-.6 5.6 M30.4 13 l-1.6 4.8'),
  slick_back: hair('M14 24 C12.4 16 15 8.6 24 8 C33 8.6 35.6 16 34 24 C33.6 20.4 32.6 18 31 16.4 C27 14.6 21 14.6 17 16.4 C15.4 18 14.4 20.4 14 24Z') + cutline('M19 13.6 C19.6 11.8 20.4 10.8 21.6 10 M24 13 V9.6 M29 13.6 C28.4 11.8 27.6 10.8 26.4 10'),
  buzz: head + '<path d="M14.4 22.6 C13.6 15 17 10.4 24 10.4 C31 10.4 34.4 15 33.6 22.6 C32.4 18.6 30.4 17.2 24 17.2 C17.6 17.2 15.6 18.6 14.4 22.6Z" fill="currentColor" fill-opacity=".34"/><path d="M14.4 22.6 C13.6 15 17 10.4 24 10.4 C31 10.4 34.4 15 33.6 22.6" fill="none" stroke="currentColor" stroke-width="1.4"/><path d="M18 14.6h.1M21 13h.1M24 12.8h.1M27 13h.1M30 14.6h.1M19.6 15.8h.1M24 15.4h.1M28.4 15.8h.1M16.6 17.2h.1M31.4 17.2h.1" stroke="currentColor" stroke-width="1.3" stroke-linecap="round"/>',
};
const g = d => `<g fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">${d}</g>`;
export const GLASSES = {
  none: g('<path d="M11 24 q3 -3 6 0 M31 24 q3 -3 6 0" /><path d="M17.5 32 q6.5 3.4 13 0" stroke-width="1.4"/>'),
  aviator: g('<path d="M6 18 Q13 16.4 21.4 18.6 C22.4 27 18 32.4 13 31.6 C7.8 30.8 5.4 24.4 6 18Z M42 18 Q35 16.4 26.6 18.6 C25.6 27 30 32.4 35 31.6 C40.2 30.8 42.6 24.4 42 18Z M21.4 18.8 H26.6 M20.8 22.6 Q24 20.8 27.2 22.6"/>'),
  wayfarer: g('<path d="M5 17.4 L21.6 18.6 L20 28.6 Q19.4 30.6 17 30.6 H11 Q8.4 30.6 7.8 28.4Z M43 17.4 L26.4 18.6 L28 28.6 Q28.6 30.6 31 30.6 H37 Q39.6 30.6 40.2 28.4Z M21.6 20.6 H26.4" stroke-width="2.7"/>'),
  round: g('<circle cx="14" cy="24" r="7.6"/><circle cx="34" cy="24" r="7.6"/><path d="M21.6 23 Q24 20.6 26.4 23"/>'),
  clear: g('<path d="M6 18.6 H21 V26.4 Q21 30 17.4 30 H9.6 Q6 30 6 26.4Z M42 18.6 H27 V26.4 Q27 30 30.6 30 H38.4 Q42 30 42 26.4Z M21 21.4 H27" stroke-width="1.2"/><path d="M10 26 l4 -4 M31 26 l4 -4" stroke-width="1"/>'),
};
// Seat, desk edge and a figure in three attitudes, drawn in one ink weight.
const fig = d => `<g fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><path d="M26 30 H46 M42 30 V44" stroke-width="1.5" opacity=".7"/>${d}</g>`;
export const STANCE = {
  sit: fig('<circle cx="15" cy="9.4" r="4.6"/><path d="M14.6 14.4 C13.2 20 13 26 13.8 32.6 L24.6 33.4 L25.4 44 M14.4 19.4 L20 26 L28 28"/>'),
  lean: fig('<circle cx="27.4" cy="12.6" r="4.6"/><path d="M23.6 16 C18.4 20 14.8 25.6 13.2 32.6 L24 33.6 L24.8 44 M21.4 19 L28.6 23.8 L35.4 28"/>'),
  side: fig('<circle cx="13.6" cy="6.4" r="4.4"/><path d="M12.8 11 C13.4 17.4 12.2 22.4 10.6 27.6 L8 44 M10.8 27.6 L17.4 34.6 L18 44 M13.2 15.6 L20.4 20.4 L29 27.6"/>'),
};
const torso = 'M17 8 C14 11 8.4 12 6.4 15.4 C5 19 4.6 34 4.8 41 H43.2 C43.4 34 43 19 41.6 15.4 C39.6 12 34 11 31 8';
export const OUTFIT = {
  blazer: g(`<path d="${torso}"/><path d="M17 8 L13.4 14 L16.6 17 L14.6 19.4 L23 33 M31 8 L34.6 14 L31.4 17 L33.4 19.4 L25 33 M23 33 V41 M17 8 L24 15 L31 8"/><path d="M22.6 15.6 h2.8 l1 2 L25 29 h-2 l-1.4-11.4Z" fill="currentColor"/><path d="M34 25.4 h4.4 v3 q-2.2 2.6 -4.4 0Z" stroke-width="1.3"/>`),
  shirt: g(`<path d="${torso}"/><path d="M17 8 L24 15.4 L31 8 M17 8 L15.6 13.4 L20 17.4 L24 15.4 L28 17.4 L32.4 13.4 L31 8"/><path d="M22.6 16.4 h2.8 l2 20 L24 40 L20.6 36.4Z" fill="currentColor"/><path d="M32 23 h6 v6 h-6Z" stroke-width="1.3"/>`),
  sweater: g(`<path d="${torso}"/><path d="M17 8 L24 26 L31 8 M14.4 9.8 L24 31 L33.6 9.8"/><path d="M23 13.6 h2 l1 1.6 L24 22 L22 15.2Z" fill="currentColor"/><path d="M5 37.6 H43 M10 37.8 V41 M15 37.8 V41 M20 37.8 V41 M25 37.8 V41 M30 37.8 V41 M35 37.8 V41 M39.6 37.8 V41" stroke-width="1.2"/>`),
};
