# Weekly usage count

**Share weekly usage count** is on by default. Change it under **Settings →
General → Privacy**. One successful check-in per UTC week counts an installation
after Lupin verifies a live Classic World capture. Turning it off stops future
check-ins. Earlier check-ins stay in the aggregate count.

The HTTPS request contains the UTC week's Monday date and a random-looking
code generated from a local seed. The code changes every week. The request
contains no screenshot, OCR, character, chat, item, account, OS or version
details. The seed stays in local settings. A failed request can retry after 24
hours during live use.

Cloudflare processes connection IPs to handle HTTPS. Worker observability is
disabled. The database stores the week and code for deduplication and an
aggregate number per week. A daily scheduled cleanup removes earlier weeks'
codes while retaining their totals. D1's free-tier backups can retain the
deleted rows for up to seven more days.

## View the totals

The database is private to the owning Cloudflare account. Run this from the
repository with a signed-in Wrangler CLI.

```sh
wrangler d1 execute lupin-usage-count --remote --config services/usage/wrangler.toml \
  --command 'SELECT week, installs FROM weekly_totals ORDER BY week DESC LIMIT 12;'
```

Each installation can count once per week. The total represents installations
that successfully checked in. To keep your own copy out of the count, turn the
setting off before starting live reading. Use Wrangler's local preview and a
separate `--persist-to` directory for test check-ins.

## Worker maintenance

The schema and Worker live under `services/usage`. For a new deployment, copy
`wrangler.example.toml` to `wrangler.toml` in that directory and enter the
D1 database ID for the deployment. The local configuration stays outside Git.
Apply pending migrations
with `wrangler d1 migrations apply USAGE --remote --config
services/usage/wrangler.toml` before deploying with `wrangler deploy --config
services/usage/wrangler.toml`. Use `--local` for the migration during development
and `wrangler dev --local --test-scheduled` with the same config and private
`--persist-to` directory. The public route accepts check-ins and returns only a
status code. Use the Cloudflare account to inspect aggregate totals.
