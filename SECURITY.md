# Security

## Reporting a problem

Please report a vulnerability privately: on this repository's **Security** tab choose **Report a vulnerability**. Do not open a public issue for something that can be exploited. Say which commit you looked at and how to reproduce it.

## What X-RAY treats as untrusted

X-RAY is pointed at projects its user did not write, so everything that comes from the audited project is input, never instruction:

- **Source files, file names and documentation.** Stage sessions are told to treat them as data. File names and matched lines are escaped before they are placed in a launch file or in the scan report, so a name cannot add its own heading or instruction.
- **A record that arrives with the project.** A `.xray/` folder (or a `<name>.engineering` folder) that this machine did not create is not used: every command that would act on it stops with `RECORD_NOT_RECOGNISED` until the owner accepts it once with `xray trust-record`. Paths and identifiers read from a record are confined to the record before any file is written.
- **Python modules in the project.** `xray setup` and `install.sh` run their helper programs from the X-RAY folder, never from the project, so a project cannot supply the modules they load.
- **Git settings of the project.** X-RAY's own Git calls switch off the file-system monitor, hooks, the signing program and the pager.

## What it does not protect against

Read `KNOWN_LIMITS.md`, "Authority and integrity" and "Plugin, first use and repeated runs", before relying on X-RAY with code you do not trust. In short:

- The edit guard in the plugin is a tripwire, not a sandbox. It sees the file-editing tools of the stage sub-agent, not the shell. A session that ignores its instructions can still change files through shell commands; `xray done` reports that afterwards, it does not prevent it.
- A stage session can write to the record it is later checked against. Approvals recorded from a conversation (`RELAYED_CHAT`) are not verified.
- A project obtained as an archive that contains its own `.git` directory can run programs through Git itself (filters and similar settings). Prefer `git clone`.
- When the code you audit is not yours, run the agent in a sandbox or container with no credentials you care about.
