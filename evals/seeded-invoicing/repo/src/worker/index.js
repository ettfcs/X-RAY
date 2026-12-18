const fs = require('fs');
const path = require('path');
const cron = require('node-cron');
const { sendReminders } = require('./reminders');

cron.schedule('0 9 * * *', sendReminders);

const jobsDir = path.join(__dirname, '../jobs');
for (const file of fs.readdirSync(jobsDir)) {
  const job = require(path.join(jobsDir, file));
  cron.schedule(job.schedule, job.run);
}
