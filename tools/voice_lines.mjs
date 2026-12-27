// Lists every recorded line: node tools/voice_lines.mjs [--json]
import { L, spoken } from '../src/story/script.js'; import { voiceKey } from '../src/audio/key.js';
const out = Object.entries(L).map(([id, [who, caption]]) => ({ id, lang: 'en', key: voiceKey(who, spoken(id)), who, text: spoken(id), caption }));
if (process.argv[2] === '--json') console.log(JSON.stringify(out)); else out.forEach(o => console.log(o.id, o.key, o.caption));
