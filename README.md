# automation-lab

Local automations, scripts, shortcuts, and computer tasks.

## First automation: Downloads housekeeping

This project includes a conservative downloads housekeeping CLI:

- dry-run by default
- explicit `apply` command for mutations
- configurable rules in TOML
- logs written to `logs/`
- `launchd` plist template in `launchd/`

## Quick start

Run a report:

```bash
./bin/downloads-housekeeping report
```

See the planned moves:

```bash
./bin/downloads-housekeeping scan
```

Apply the moves:

```bash
./bin/downloads-housekeeping apply
```
