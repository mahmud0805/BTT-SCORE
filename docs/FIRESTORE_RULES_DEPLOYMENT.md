# Firestore Rules Deployment

The repository contains `firebase.json` and `firestore.rules`. The rules are **not deployed automatically** by the Android APK build.

## One-time GitHub setup

In the GitHub repository, open **Settings → Secrets and variables → Actions → New repository secret** and add:

- `FIREBASE_PROJECT_ID`: the Firebase project ID (not the display name).
- `FIREBASE_SERVICE_ACCOUNT_BTT_SCORE`: the full JSON key for a dedicated Google Cloud service account.

Grant that service account the minimum permissions required to deploy Firebase Security Rules (Firebase Rules Admin / Firebase project deployment permissions). Keep the JSON private; never commit it to the repository or paste it into chat.

## Deploy

Open **Actions → Deploy Firestore Security Rules → Run workflow**. Confirm the selected branch is `main`. The workflow authenticates using the service-account secret and runs:

```bash
firebase deploy --only firestore:rules --project "$FIREBASE_PROJECT_ID" --non-interactive
```

A successful GitHub Actions run confirms deployment. A successful Android APK build does **not** confirm Firestore Rules deployment.

## After deployment

Test with separate accounts:
- A normal player can read their own reward adjustment history, but cannot create, update, or delete adjustment audit records.
- A normal player cannot read another player's private reward adjustment history.
- An authorized admin can read the audit history and create adjustment records.
- No account can edit or delete an existing adjustment record.

The app still needs real-device testing against the production Firebase project after deployment.
