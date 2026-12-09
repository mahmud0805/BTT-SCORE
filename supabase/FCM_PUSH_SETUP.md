# BTT SCORE remote push notifications

## Architecture
- Android devices subscribe to Firebase Cloud Messaging topic btt_team after app startup.
- The send-team-notification Supabase Edge Function accepts messages only from a Firebase user whose verified custom claim is admin: true.
- The function signs a short-lived Google OAuth assertion server-side and sends through FCM HTTP v1. No service-account key is shipped in the APK.
- FCM has no per-message charge; Supabase and Firebase free-tier quotas still apply.

## Owner setup (required before delivery works)
1. In Firebase Console for project btt-score, open Project settings → Service accounts and generate a private key for a dedicated service account with Firebase Cloud Messaging send permission.
2. Store the entire JSON securely as the Supabase Edge Function secret FIREBASE_SERVICE_ACCOUNT_JSON. Never commit it to GitHub or put it in the APK.
3. Deploy send-team-notification with Supabase CLI.
4. Confirm the BTT admin account has the server-side Firebase custom claim admin: true.
5. Install the integrated APK on devices and allow notifications. Android 13+ requires notification permission.

## Current limitations
- First version sends to one shared topic btt_team; per-team topics are a later multi-team enhancement.
- Android topic subscription and notification receiver are implemented. Admin composer UI and actual delivery test remain.
- Do not enable paid billing plans just to test; observe free-tier quotas.
