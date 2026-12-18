// Suggests a free time for a haircut from the shop's bookings on the chosen day.
import { createClient } from "https://esm.sh/@supabase/supabase-js@2.43.4";

const MODEL = "gpt-4o-mini";
const MAX_TOKENS = 200;
const DAILY_LIMIT = 10;
const MAX_PREFERENCES_LENGTH = 200;

const json = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });

Deno.serve(async (req) => {
  const supabase = createClient(Deno.env.get("SUPABASE_URL")!, Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!);

  const token = (req.headers.get("Authorization") ?? "").replace("Bearer ", "");
  const { data: auth, error: authError } = await supabase.auth.getUser(token);
  if (authError || !auth.user) return json({ error: "unauthorized" }, 401);

  const { shop_id, day, preferences } = await req.json();
  if (!shop_id || !/^\d{4}-\d{2}-\d{2}$/.test(day ?? "")) {
    return json({ error: "shop_id and day (YYYY-MM-DD) are required" }, 400);
  }

  const { data: shop } = await supabase
    .from("shops")
    .select("name, opens_at, closes_at")
    .eq("id", shop_id)
    .maybeSingle();
  if (!shop) return json({ error: "shop not found" }, 404);

  const { data: used, error: quotaError } = await supabase.rpc("consume_ai_quota", {
    p_user: auth.user.id,
    p_limit: DAILY_LIMIT,
  });
  if (quotaError) {
    console.error("quota check failed", quotaError.message);
    return json({ error: "quota check failed" }, 500);
  }
  if (used === null) return json({ error: "daily suggestion limit reached" }, 429);

  const { data: taken } = await supabase
    .from("appointments")
    .select("starts_at")
    .eq("shop_id", shop_id)
    .neq("status", "cancelled")
    .gte("starts_at", `${day}T00:00:00+03:00`)
    .lte("starts_at", `${day}T23:59:59+03:00`)
    .limit(100);

  const wish = String(preferences ?? "").slice(0, MAX_PREFERENCES_LENGTH);
  const prompt = [
    `Shop "${shop.name}" is open ${shop.opens_at} to ${shop.closes_at} on ${day}.`,
    `Taken start times (UTC): ${(taken ?? []).map((t) => t.starts_at).join(", ") || "none"}.`,
    `Customer preference: ${wish || "none"}.`,
    "Suggest one free 30 minute slot in Istanbul time. Answer in Turkish, one sentence.",
  ].join("\n");

  const res = await fetch("https://api.openai.com/v1/chat/completions", {
    method: "POST",
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${Deno.env.get("OPENAI_API_KEY")}` },
    body: JSON.stringify({ model: MODEL, max_tokens: MAX_TOKENS, messages: [{ role: "user", content: prompt }] }),
  });
  if (!res.ok) {
    console.error("openai error", res.status, await res.text());
    return json({ error: "suggestion unavailable" }, 502);
  }

  const completion = await res.json();
  return json({
    suggestion: completion.choices?.[0]?.message?.content ?? "",
    remaining: DAILY_LIMIT - used,
  });
});
