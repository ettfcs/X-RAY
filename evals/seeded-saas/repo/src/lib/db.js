const notes = [];
const users = [];
const summaries = [];
module.exports = {
  listUsers: async () => users,
  deleteUser: async (id) => users.splice(users.findIndex((u) => u.id === id), 1),
  listNotes: async (userId, limit) => notes.filter((n) => n.userId === userId).slice(0, limit),
  listAllNotes: async () => notes,
  countSummariesToday: async (userId) =>
    summaries.filter((s) => s.userId === userId && s.day === new Date().toISOString().slice(0, 10)).length,
  recordSummary: async (userId) => summaries.push({ userId, day: new Date().toISOString().slice(0, 10) }),
};
