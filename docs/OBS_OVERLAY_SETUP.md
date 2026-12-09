# BTT SCORE — OBS / Streamlabs Live Scoreboard

The overlay is a read-only browser graphic. It subscribes to the public legacy Firestore collections \`matches\` and \`matchEvents\` and refreshes automatically when an admin changes the score or match clock in BTT SCORE.

## Browser Source URL

After GitHub Pages is enabled and deployed:

\`https://mahmud0805.github.io/BTT-SCORE/overlay/\`

To lock the overlay to one match, add its numeric match ID:

\`https://mahmud0805.github.io/BTT-SCORE/overlay/?match=123\`

Without \`?match=\`, it automatically selects a Live match, then the next non-completed match, then the latest match.

## OBS setup
1. In OBS, add **Sources → + → Browser**.
2. Paste the URL above.
3. Set width to **1100** and height to **260** (or adjust to fit the scene).
4. Enable **Shutdown source when not visible** only if you want the connection to pause while hidden; otherwise leave it disabled.
5. In Streamlabs Desktop, add a **Browser Source** and use the same URL.

## Data and security
- This page only reads match and event data. It contains no admin credential and performs no Firestore writes.
- Firestore rules currently allow public reads for the legacy \`matches\` and \`matchEvents\` collections. Do not make these collections private without replacing the overlay's read path.
- The Firebase web API key is a client identifier, not an admin secret. Firestore security rules remain the access control.
- The overlay uses the score convention in the app: \`Goal\` and \`Penalty Goal\` count for BTT; \`Opponent Goal\` counts for the opponent.
- Public hosting requires GitHub Pages to be available for this repository. If Pages is not enabled, open **Repository Settings → Pages**, choose **GitHub Actions** as the build/deployment source, then rerun the **Deploy BTT SCORE OBS Overlay** workflow.
- This overlay reads the existing legacy BTT collections. It does not yet read separate team-scoped \`teams/{teamId}/matches\` collections.

No paid overlay service is required. Firebase and GitHub usage remains subject to their free-tier quotas and terms.
