const express = require("express");
const { requireUser } = require("./lib/auth");
const { startJobs } = require("./jobs");

const app = express();
app.use(express.json());

app.use("/api/health", require("./routes/health"));
app.use("/api/chat", require("./routes/chat"));
app.use("/api/otp", require("./routes/otp"));
app.use("/api/admin", requireUser, require("./routes/admin"));
app.use("/api/notes", requireUser, require("./routes/notes"));
app.use("/api/summary", requireUser, require("./routes/summary"));

startJobs(process.env.ENABLED_JOBS || "digest,reindex");
app.listen(process.env.PORT || 3000);
