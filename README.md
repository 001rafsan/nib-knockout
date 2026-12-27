# R - PenFight

[![Download APK v2.0.0](https://img.shields.io/badge/Download_APK-v2.0.0-5B00D6?style=for-the-badge&logo=android&logoColor=white)](https://github.com/001rafsan/nib-knockout/raw/main/releases/R-PenFight-2.0.0.apk)
[![Live Page](https://img.shields.io/badge/App_Page-Live-10B981?style=for-the-badge)](https://001rafsan.github.io/nib-knockout/)

A cinematic 3D pen-fight story game set in a Bangladeshi school. You are the new student in Class 12 at Dhanshiri International School, and in this class every argument is settled with a pen: flick yours, and knock the other one off the desk.

Built on [pen-fight-3d](https://github.com/vivekmishraishere/pen-fight-3d) by Vivek Mishra. The story, engine, characters and art come from that project. This version changes the language to English and moves the setting to Bangladesh. See [Credits and rights](#credits-and-rights).

- Story mode with voiced characters, choices and several rivals
- Real pen physics (Rapier): weight, length, spin and balance all matter
- 8 pens to win
- No ads, no accounts, works offline once installed

## Run it

Needs Node.js 24 or newer.

```bash
npm install
npm run dev       # http://localhost:5178
npm run build     # finished game in dist/
npm run preview   # http://localhost:5179
```

## Android app

```bash
npm run apk
```

This builds the game, copies it into the Android project and makes a debug APK. It needs the Android SDK and a JDK. The app runs in landscape.

`releases/R-PenFight-2.0.0.apk` is this game, signed for release (about 80 MB, Android 8.0 or newer). `R-PenFight-1.1.0.apk` is the earlier version.

## Memory

The full class of characters is heavy. Settings > Quality > **Low** needs the least memory, about 1 GB. Low and Medium use half-size textures. High can need more than 3 GB. Phones and tablets start on Low, and computers that report 8 GB of memory or less start on Medium. Reload the page after changing this, because textures are sized when the game loads.

## Folders

| Folder | What is in it |
|---|---|
| `src/` | Game code: `story/`, `chars/`, `pens/`, `world/`, `audio/`, `ui/` |
| `public/` | Models, textures, voices and music |
| `tools/` | Scripts that make and test the assets |
| `dev-docs/` | Technical notes |
| `android/` | Capacitor Android project |
| `docs/` | App web page and privacy policy |
| `old-game/` | The earlier two-player and CPU version of this game |

All spoken lines and subtitles are in `src/story/script.js`.

Pen physics tests: `node tools/pens/test.mjs energy tunnel rounds rules opening ai plan balance`

## Credits and rights

- Original game: [pen-fight-3d](https://github.com/vivekmishraishere/pen-fight-3d) by Vivek Mishra. That repository has no licence file, so its author keeps all rights. Get the author's permission before publishing or distributing this version.
- Models, textures, voices, music and libraries: see [THIRD_PARTY.md](THIRD_PARTY.md).
