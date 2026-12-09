# BTT SCORE owner setup checklist

The Android app features are built by GitHub Actions. These owner-side steps cannot be completed safely from source-code commits alone.

## 1. Enable the OBS overlay hosting
1. Open the GitHub repository Settings → Pages.
2. Set the build and deployment source to **GitHub Actions**.
3. Rerun **Deploy BTT SCORE OBS Overlay**.
4. Confirm the deployment job succeeds before using the Browser Source URL in OBS.

The workflow already requests Pages write and OIDC permissions. GitHub currently blocks the workflow from creating the Pages site automatically, so the repository owner must enable Pages once in Settings.

## 2. Complete remote push notification setup
The `send-team-notification` Supabase Edge Function has been deployed successfully.

To enable real delivery:
1. In Firebase Console for project `btt-score`, create or select a dedicated service account with Firebase Cloud Messaging send permission.
2. In Supabase Dashboard → Edge Functions → Secrets, add `FIREBASE_SERVICE_ACCOUNT_JSON` with the full service-account JSON. Do not commit this JSON to GitHub or include it in the APK.
3. Confirm the two BTT admin accounts have the Firebase custom claim `admin: true`.
4. Install the integrated APK on team devices and grant Android notification permission.
5. From Admin Dashboard → Notifications, send a test announcement.

The FCM function rejects unauthenticated users and verifies the Firebase admin claim before sending. Until the service-account secret is present, the endpoint intentionally returns a configuration error.

## 3. Publish Firestore security rules
The repository contains the current Firestore rules, but Firebase does not publish rules just because the APK is rebuilt. Review and publish the rules from Firebase Console → Firestore Database → Rules. Check the team membership, reports, votes, rewards, tournament and legacy match permissions before publishing.

## 4. Integrated device checks
After the final APK build:
- Secure a guest account with email/password, then sign out and sign back in.
- Confirm player profile and team membership remain attached to the same UID after guest account linking.
- Verify push notification receipt on at least two devices.
- Test match scoring offline, then reconnect and confirm cloud sync.
- Test Admin and normal-user access separately.
- Confirm OBS overlay updates when the live match score or clock changes.

Do not treat GitHub's successful APK build as proof of these real-device checks.
