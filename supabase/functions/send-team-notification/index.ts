import { createRemoteJWKSet, jwtVerify, SignJWT, importPKCS8 } from "npm:jose@5.9.6";

const PROJECT_ID = "btt-score";
const FIREBASE_JWKS = createRemoteJWKSet(new URL("https://www.googleapis.com/service_accounts/v1/jwk/securetoken@system.gserviceaccount.com"));
const corsHeaders = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Headers": "authorization, x-firebase-token, content-type",
  "Access-Control-Allow-Methods": "POST, OPTIONS",
};
function response(body: unknown, status = 200) {
  return new Response(JSON.stringify(body), { status, headers: { ...corsHeaders, "Content-Type": "application/json" } });
}
async function getGoogleToken(sa: { client_email: string; private_key: string }) {
  const key = await importPKCS8(sa.private_key, "RS256");
  const now = Math.floor(Date.now() / 1000);
  const assertion = await new SignJWT({ scope: "https://www.googleapis.com/auth/firebase.messaging" })
    .setProtectedHeader({ alg: "RS256", typ: "JWT" })
    .setIssuer(sa.client_email).setSubject(sa.client_email)
    .setAudience("https://oauth2.googleapis.com/token")
    .setIssuedAt(now).setExpirationTime(now + 3600).sign(key);
  const tokenResponse = await fetch("https://oauth2.googleapis.com/token", {
    method: "POST", headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body: new URLSearchParams({ grant_type: "urn:ietf:params:oauth:grant-type:jwt-bearer", assertion }),
  });
  const tokenData = await tokenResponse.json();
  if (!tokenResponse.ok || typeof tokenData.access_token !== "string") throw new Error("Google service authentication failed.");
  return tokenData.access_token as string;
}
Deno.serve(async (req: Request) => {
  if (req.method === "OPTIONS") return new Response("ok", { headers: corsHeaders });
  if (req.method !== "POST") return response({ error: "Method not allowed" }, 405);
  const token = req.headers.get("x-firebase-token") ?? req.headers.get("authorization")?.replace(/^Bearer\s+/i, "");
  if (!token) return response({ error: "Admin sign-in is required." }, 401);
  try {
    const verified = await jwtVerify(token, FIREBASE_JWKS, { issuer: "https://securetoken.google.com/" + PROJECT_ID, audience: PROJECT_ID });
    if (verified.payload.admin !== true) return response({ error: "Only a verified BTT admin can send team notifications." }, 403);
  } catch {
    return response({ error: "Firebase admin session is invalid or expired." }, 401);
  }
  let input: { title?: string; body?: string };
  try { input = await req.json(); } catch { return response({ error: "Invalid JSON body." }, 400); }
  const title = (input.title ?? "").trim();
  const body = (input.body ?? "").trim();
  if (!title || title.length > 80 || !body || body.length > 220) return response({ error: "Title (1–80 chars) and message (1–220 chars) are required." }, 400);
  const raw = Deno.env.get("FIREBASE_SERVICE_ACCOUNT_JSON");
  if (!raw) return response({ error: "Push service is not configured yet. Add the Firebase service-account secret." }, 503);
  try {
    const sa = JSON.parse(raw);
    if (sa.project_id !== PROJECT_ID || typeof sa.client_email !== "string" || typeof sa.private_key !== "string") {
      return response({ error: "Firebase service-account configuration is invalid." }, 503);
    }
    const accessToken = await getGoogleToken(sa);
    const send = await fetch("https://fcm.googleapis.com/v1/projects/" + PROJECT_ID + "/messages:send", {
      method: "POST",
      headers: { Authorization: "Bearer " + accessToken, "Content-Type": "application/json" },
      body: JSON.stringify({ message: {
        topic: "btt_team", notification: { title, body },
        android: { priority: "HIGH", notification: { channel_id: "btt_team_updates" } },
        data: { title, body, type: "team_announcement" },
      } }),
    });
    const result = await send.json();
    if (!send.ok) return response({ error: "FCM could not send the notification.", detail: result.error?.message ?? "Unknown FCM error." }, 502);
    return response({ success: true, messageId: result.name });
  } catch (e) {
    return response({ error: "Push notification service failed.", detail: e instanceof Error ? e.message : "Unknown error." }, 502);
  }
});
