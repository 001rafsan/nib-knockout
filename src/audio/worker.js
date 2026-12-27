import { render } from './sounds.js';
onmessage = e => { for (const key of e.data) { try { const o = render(key); postMessage({ key, ...o }, o.ch.map(c => c.buffer)); } catch (err) { postMessage({ key, error: String(err) }); } } };
