// Sends a reminder SMS for appointments that start within the next 24 hours.
// Called hourly by the Supabase scheduler, which passes the x-cron-secret header.
import { createClient } from "https://esm.sh/@supabase/supabase-js@2.43.4";

const NETGSM_URL = "https://api.netgsm.com.tr/sms/rest/v2/send";
const WINDOW_MS = 24 * 60 * 60 * 1000;

Deno.serve(async (req) => {
  if (req.headers.get("x-cron-secret") !== Deno.env.get("CRON_SECRET")) {
    return new Response("forbidden", { status: 403 });
  }

  const supabase = createClient(Deno.env.get("SUPABASE_URL")!, Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!);
  const now = new Date();
  const { data: due } = await supabase
    .from("appointments")
    .select("id, customer_phone, starts_at")
    .eq("status", "booked")
    .is("reminder_sent_at", null)
    .gte("starts_at", now.toISOString())
    .lt("starts_at", new Date(now.getTime() + WINDOW_MS).toISOString());

  const credentials = btoa(`${Deno.env.get("NETGSM_USERCODE")}:${Deno.env.get("NETGSM_PASSWORD")}`);
  for (const appt of due ?? []) {
    const clock = { timeZone: "Europe/Istanbul", timeStyle: "short" } as const;
    const time = new Date(appt.starts_at).toLocaleTimeString("tr-TR", clock);
    try {
      const res = await fetch(NETGSM_URL, {
        method: "POST",
        headers: { "Content-Type": "application/json", Authorization: `Basic ${credentials}` },
        body: JSON.stringify({
          msgheader: Deno.env.get("NETGSM_HEADER"),
          encoding: "TR",
          messages: [{ msg: `Hatırlatma: berber randevunuz saat ${time}.`, no: appt.customer_phone }],
        }),
      });
      if (!res.ok) throw new Error("netgsm");
      await supabase.from("sms_log").insert({ appointment_id: appt.id, kind: "reminder" });
    } catch (_err) {
      console.log("sms error");
    }
    await supabase.from("appointments").update({ reminder_sent_at: new Date().toISOString() }).eq("id", appt.id);
  }

  return new Response(JSON.stringify({ sent: true }), { status: 200, headers: { "Content-Type": "application/json" } });
});
