# Nib Knockout 3D

Pen flick kore rival-er pen table theke fele dao. Je age 2 round jitbe, se match jitbe.
Sob graphics ar sound code diye banano, kono baire-r asset nei.

## Folder
- `web/index.html` + `web/game3d.js` : 3D game (three.js + Rapier physics)
- `web/shared.js` : pen/table data, save, synth sound, 2D art (shop preview, table texture)
- `web/lib/` : three.js ar Rapier-er local copy (offline o Android-e kaj kore)
- `web/2d/` : purono 2D version
- `android/` : Capacitor Android project

## Physics (Rapier, WASM)
- Asol rigid body: gravity, friction, bounce, spin, CCD (druto pen ekta arekta-ke bhed kore jay na)
- Pen kinara theke sotti sotti ulte nichey pore, floor ba table-er paye dhakka khay
- Table onujayi friction alada: Zen beshi grippy, Frozen Lake khub slippery
- CPU proti shot-er age lukano ekta physics world-e onek shot try kore (Hard-e 40 ta), tarpor best-ta ney
- Knockout hole slow-motion, sathe spark, camera shake ar vibration

## Chalano
```
npm run serve      # http://localhost:8080
```
Note: ES module bebohar kore, tai file:// diye khulle cholbe na. Server lagbe.

## Android APK
Lagbe: JDK 21 ar Android SDK (platform 37).
```
npm run apk
# android/app/build/outputs/apk/debug/app-debug.apk
```
