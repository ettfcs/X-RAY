// Rebuilds the external search index from scratch.
module.exports = {
  schedule: "* * * * *",
  run: async () => {
    const res = await fetch("https://search.example.com/v1/reindex", {
      method: "POST",
      headers: { Authorization: `Bearer ${process.env.SEARCH_API_KEY}` },
    });
    if (!res.ok) throw new Error("reindex failed");
  },
};
