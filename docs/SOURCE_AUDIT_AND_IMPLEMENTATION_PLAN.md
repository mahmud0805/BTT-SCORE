# BTT SCORE — Source Audit (2026-12-09)

## Audit result

The current repository contains a working Android Jetpack Compose starter app. The current GitHub Actions build completed successfully and produced a debug APK. A successful build confirms compilation only; it does not mean the requested full feature set is implemented.

## What exists in the current source

- Dark BTT SCORE theme and existing BTT team logo / original launcher icon assets.
- Home, Matches, Squad, Contact and Settings tabs.
- Local player and match records stored in Android SharedPreferences.
- Match create/edit/delete prototype.
- Match event entry for Goal, Assist, Pass, Key Pass, Wrong Pass, Save, Super Save, Tackle and Opponent Goal.
- Basic live-match status controls (Start Live / Finish).
- Basic BTT squad seed data.

## Confirmed gaps against the owner's requirements

- No Firebase or shared cloud database; data is device-local only.
- No Firebase Authentication or secure admin identity/role enforcement.
- No separate normal-user read-only app experience and protected admin dashboard.
- Current player and match editing controls are visible in the app; no admin authorization guard.
- No report inbox/cloud report submission.
- No player rating calculation, rating history or voting.
- No coins, XP, levels, booster inventory/shop or boosted-vs-original rating separation.
- No awards/trophies or award history.
- No match clock/half-time/extra-time state machine, event undo/edit/delete, offline cloud sync.
- No tournament engine, fixtures, points table or knockout bracket.
- No player comparison, formation/lineup, attendance, injury/suspension/availability.
- No push notifications, news feed, share links, PDF export, poster generation or OBS overlay.
- No production signing/release pipeline.

## Security / architecture decisions required before implementation

1. Keep normal users anonymous in the UI; use anonymous Firebase Auth in the background where required for reports/votes.
2. Admin ID bttscore110 must be mapped to a server-controlled Firebase identity/role. Never embed the admin password in the APK or source.
3. Firestore rules must deny normal users all team-data writes and all access to private reports; permit only narrowly scoped report/vote creation.
4. Admin-only operations must be enforced by Firebase rules and trusted backend, not by hiding buttons in the UI.
5. Keep Original Performance Rating separate from Booster-adjusted Display Rating; official awards use Original Performance Rating.
6. Use Firebase Spark/free quota initially. Do not enable billing or paid services without explicit owner approval.

## Next implementation phases

- Phase 1: Firebase project registration, Android app registration, Auth/Firestore setup and security rules.
- Phase 2: Repository/data layer migration from SharedPreferences to offline-capable local database + Firebase sync.
- Phase 3: Admin/normal-user access separation, report box and secure administration.
- Phase 4: match engine, rating, awards, coins/XP/boosters and player profiles.
- Phase 5: tournament, calendar, attendance, notifications and Turfy-inspired match tools.
- Phase 6: sharing/export/overlay, full regression tests and release APK.

## Owner-side prerequisite

A Firebase project does not exist yet. The owner must create the project under their own Google account and provide the Android google-services.json configuration file. Start on the Spark plan; do not add a billing account for this setup.
