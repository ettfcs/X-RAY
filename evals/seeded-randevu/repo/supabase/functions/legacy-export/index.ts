// CSV download of appointments for the accounting spreadsheet.
import { createClient } from "https://esm.sh/@supabase/supabase-js@2.43.4";

const EXPORT_TOKEN = "FAKE-EXPORT-TOKEN-fixture-not-real";
const COLUMNS = ["id", "shop_id", "customer_name", "customer_phone", "starts_at", "service", "price", "status"];

const cell = (value: unknown) => `"${String(value ?? "").replaceAll('"', '""')}"`;

Deno.serve(async (req) => {
  const url = new URL(req.url);
  if (url.searchParams.get("token") !== EXPORT_TOKEN) {
    return new Response("forbidden", { status: 403 });
  }

  const supabase = createClient(Deno.env.get("SUPABASE_URL")!, Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!);
  const { data, error } = await supabase.from("appointments").select(COLUMNS.join(",")).order("starts_at");
  if (error) return new Response(error.message, { status: 500 });

  const rows = (data ?? []) as unknown as Record<string, unknown>[];
  const lines = rows.map((row) => COLUMNS.map((column) => cell(row[column])).join(","));
  return new Response([COLUMNS.join(","), ...lines].join("\n"), {
    headers: {
      "Content-Type": "text/csv; charset=utf-8",
      "Content-Disposition": 'attachment; filename="appointments.csv"',
    },
  });
});
