# Firebase setup and security (BTT SCORE)

## Current status
This repository now contains a starter Firestore security policy. It is **not active** until it is deployed to the Firebase project. The Android app is not yet connected to a real Firebase project.

## Required Firebase project setup
1. Create a Firebase project on the owner's Google account. Keep the project on the no-cost Spark plan; do not add a billing account.
2. Register an Android app with package name `com.bttscore.app`.
3. Download the real `google-services.json` and provide it to the developer. Never use a made-up config.
4. Enable Firestore Database and Anonymous Authentication. Enable Email/Password Authentication for the admin account.
5. Keep Google Analytics optional/off if desired.

## Admin security model
- The admin ID `bttscore110` is an app-facing identifier only.
- Admin privilege must be granted server-side as the Firebase custom claim `admin: true`. Never let the Android client set its own role.
- Never put the admin password in source code, Git, chat, or the APK.
- Until a trusted server-side provisioning method is configured, admin write access remains unavailable.

## Data access policy
- Public team data (players, matches, tournaments, seasons, leaderboards, announcements) is readable by users.
- Only authenticated admins with the custom claim can write team data.
- Anonymous authenticated app users may create a constrained report or one vote per match per Firebase installation.
- Reports and votes are not publicly readable.
- Unlisted collections are denied by default.

## Important limitations / next work
- Rules in `firestore.rules` are a secure starting point, not a substitute for backend validation or testing.
- The vote document ID convention is `<matchId>_<Firebase-UID>`; app code must follow it.
- Admin claim provisioning and any privileged aggregation must use a trusted server environment. Do not expose service-account keys in the Android app or repository.
- Firestore rules are not deployed by committing these files. Deployment requires the project owner to authenticate with Firebase CLI and explicitly deploy.
- Free Spark quotas apply. Do not upgrade to Blaze or enable billing without the owner's explicit decision.
