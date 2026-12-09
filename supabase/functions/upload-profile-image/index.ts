import { createClient } from "npm:@supabase/supabase-js@2.49.1";
import { createRemoteJWKSet, jwtVerify } from "npm:jose@5.9.6";

const PROJECT_ID = "btt-score";
const BUCKET = "user-media";
const MAX_BYTES = 5 * 1024 * 1024;
const ALLOWED_TYPES = new Set(["image/jpeg", "image/png", "image/webp"]);
const FIREBASE_JWKS = createRemoteJWKSet(
  new URL("https://www.googleapis.com/service_accounts/v1/jwk/securetoken@system.gserviceaccount.com"),
);

const corsHeaders = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Headers": "authorization, x-firebase-token, x-team-id, x-image-kind, x-file-name, content-type",
  "Access-Control-Allow-Methods": "POST, OPTIONS",
};

function response(body: unknown, status = 200) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { ...corsHeaders, "Content-Type": "application/json" },
  });
}

Deno.serve(async (req: Request) => {
  if (req.method === "OPTIONS") return new Response("ok", { headers: corsHeaders });
  if (req.method !== "POST") return response({ error: "Method not allowed" }, 405);

  const token = req.headers.get("x-firebase-token") ??
    req.headers.get("authorization")?.replace(/^Bearer\s+/i, "");
  if (!token) return response({ error: "Firebase sign-in is required." }, 401);

  let uid = "";
  try {
    const verified = await jwtVerify(token, FIREBASE_JWKS, {
      issuer: `https://securetoken.google.com/${PROJECT_ID}`,
      audience: PROJECT_ID,
    });
    uid = typeof verified.payload.sub === "string" ? verified.payload.sub : "";
    if (!uid) throw new Error("Missing Firebase UID");
  } catch {
    return response({ error: "Firebase session is invalid or expired." }, 401);
  }

  const contentType = (req.headers.get("content-type") ?? "").split(";")[0].trim().toLowerCase();
  if (!ALLOWED_TYPES.has(contentType)) {
    return response({ error: "Only JPEG, PNG, and WebP images are allowed." }, 415);
  }

  const declaredSize = Number(req.headers.get("content-length") ?? "0");
  if (declaredSize > MAX_BYTES) return response({ error: "Image must be 5 MB or smaller." }, 413);

  const bytes = new Uint8Array(await req.arrayBuffer());
  if (bytes.byteLength === 0) return response({ error: "Image file is empty." }, 400);
  if (bytes.byteLength > MAX_BYTES) return response({ error: "Image must be 5 MB or smaller." }, 413);

  const extension = contentType === "image/jpeg" ? "jpg" : contentType.split("/")[1];
  const teamId = req.headers.get("x-team-id")?.trim() ?? "";
  const imageKind = req.headers.get("x-image-kind")?.trim().toLowerCase() ?? "profile";
  let objectPath = `profiles/${uid}/profile/${crypto.randomUUID()}.${extension}`;

  if (!teamId && ["profile", "cover"].includes(imageKind)) {
    objectPath = `profiles/${uid}/${imageKind}/${crypto.randomUUID()}.${extension}`;
  } else if (teamId || !["profile", "cover"].includes(imageKind)) {
    if (!/^[A-Za-z0-9_-]{1,128}$/.test(teamId) || !["logo", "cover"].includes(imageKind)) {
      return response({ error: "A valid team ID and image type are required." }, 400);
    }
    // Firestore evaluates the caller token against membership read rules.
    const membershipUrl = `https://firestore.googleapis.com/v1/projects/${PROJECT_ID}/databases/(default)/documents/teamMemberships/${encodeURIComponent(teamId + "_" + uid)}`;
    const membershipResponse = await fetch(membershipUrl, { headers: { Authorization: `Bearer ${token}` } });
    if (!membershipResponse.ok) return response({ error: "Team image upload is not authorized." }, 403);
    const membership = await membershipResponse.json();
    const fields = membership.fields ?? {};
    if (fields.role?.stringValue !== "ADMIN" || fields.status?.stringValue !== "Active" || fields.teamId?.stringValue !== teamId || fields.userUid?.stringValue !== uid) {
      return response({ error: "Only an active team admin can change team images." }, 403);
    }
    objectPath = `teams/${teamId}/${imageKind}/${crypto.randomUUID()}.${extension}`;
  }

  const supabaseUrl = Deno.env.get("SUPABASE_URL");
  const serviceRoleKey = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY");
  if (!supabaseUrl || !serviceRoleKey) {
    return response({ error: "Image service is not configured by the project owner." }, 503);
  }

  const storage = createClient(supabaseUrl, serviceRoleKey, {
    auth: { persistSession: false, autoRefreshToken: false },
  });
  const { error: uploadError } = await storage.storage.from(BUCKET).upload(objectPath, bytes, {
    contentType,
    cacheControl: "3600",
    upsert: false,
  });
  if (uploadError) return response({ error: "Image upload failed.", detail: uploadError.message }, 502);

  const { data } = storage.storage.from(BUCKET).getPublicUrl(objectPath);
  return response({ url: data.publicUrl, path: objectPath, uid });
});
