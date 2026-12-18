import { useEffect, useState } from "react";

export default function Dashboard({ user }) {
  const [notes, setNotes] = useState([]);
  const [summary, setSummary] = useState("");

  useEffect(() => {
    fetch("/api/notes", { headers: { "x-user": JSON.stringify(user) } })
      .then((r) => r.json())
      .then(setNotes);
    fetch("/api/chat", { method: "POST", body: JSON.stringify({ messages: [{ role: "user", content: "Summarise my notes" }] }) })
      .then((r) => r.json())
      .then((m) => setSummary(m.content));
  });

  return <main><p>{summary}</p>{notes.map((n) => <p key={n.id}>{n.text}</p>)}</main>;
}
