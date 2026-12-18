const cron = require("node-cron");

function startJobs(list) {
  for (const name of list.split(",")) {
    const job = require(`./${name.trim()}`);
    cron.schedule(job.schedule, job.run);
  }
}

module.exports = { startJobs };
