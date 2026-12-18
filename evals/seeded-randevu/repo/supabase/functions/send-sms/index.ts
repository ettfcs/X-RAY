// Sends a single SMS through Netgsm. The app calls this after a booking is saved.

const NETGSM_URL = "https://api.netgsm.com.tr/sms/rest/v2/send";
const headers = { "Content-Type": "application/json" };

Deno.serve(async (req) => {
  const { to, text } = await req.json();
  if (!to || !text) {
    return new Response(JSON.stringify({ error: "to and text are required" }), { status: 400, headers });
  }

  const credentials = btoa(`${Deno.env.get("NETGSM_USERCODE")}:${Deno.env.get("NETGSM_PASSWORD")}`);
  const res = await fetch(NETGSM_URL, {
    method: "POST",
    headers: { ...headers, Authorization: `Basic ${credentials}` },
    body: JSON.stringify({
      msgheader: Deno.env.get("NETGSM_HEADER"),
      encoding: "TR",
      messages: [{ msg: text, no: to }],
    }),
  });
  if (!res.ok) {
    console.error("netgsm error", res.status, await res.text());
    return new Response(JSON.stringify({ error: "sms provider error" }), { status: 502, headers });
  }
  return new Response(JSON.stringify({ sent: true }), { status: 200, headers });
});
