# Run the console on your own host

Use a trusted checkout and a current Docker Engine with Docker Compose. Use [Engine 28 or later](https://docs.docker.com/engine/network/port-publishing/) for loopback port isolation. Run these commands from the repository root in a private terminal.

```sh
docker compose build --pull
docker compose run --rm console init 'Team name'
docker compose up -d --wait
```

Save the owner key printed by `init` in a password manager. Open [the console](http://127.0.0.1:8787/) and use that key to sign in. Issue separate keys to team members. Give upload jobs an `ingest` key. Model provider keys stay on the machines that run model reviews.

[Compose waits](https://docs.docker.com/reference/cli/docker/compose/up/) for the HTTP health check. To check again, run `docker compose ps` or open [the health endpoint](http://127.0.0.1:8787/health). The service listens on port 8787 in its container. The host publishes the port on loopback. For a remote host, keep this binding and run `ssh -N -L 127.0.0.1:8787:127.0.0.1:8787 user@host` on your own machine. Open the same local URL while the tunnel is active.

## Size a small host

Compose limits the service to one CPU, 512 MiB of memory and 64 tasks including threads. Docker rotates [local logs](https://docs.docker.com/engine/logging/drivers/local/) at 5 MiB and keeps up to three files. The SQLite volume grows separately. Leave room for the host, backups and any other containers.

On Linux with Python 3.12.16, a local run peaked at about 23 MiB of resident memory. Three teams each imported the [shipping example](shipping.json) under 20 repository names. Four concurrent clients then read team state 120 times in total. The server and clients shared a single Python process outside Docker. Larger reports and concurrent imports can use much more memory. Each team can store up to 8 MiB of summaries, which expand when decoded.

For a larger sample, [fill a temporary team history](../../tests/performance.md#size-a-team-history). Check peak memory, the four read times and the first read after restart. A larger CPU limit alone cannot remove SQLite write contention. If teams need physical isolation, give each its own instance, port, private volume, keys and backup policy.

Measure your own workload with `docker compose stats`. To change the [CPU and memory limits](https://docs.docker.com/reference/compose-file/container-spec/), set both variables in the shell or the project's `.env` file. Check the resolved settings and recreate the service.

```sh
export ANTI_SLOP_CPUS=1.5 ANTI_SLOP_MEMORY=768m
docker compose config
docker compose up -d --wait
```

The [health check](https://docs.docker.com/reference/dockerfile/#healthcheck) connects directly to loopback and expects HTTP 200 with `{"ok":true}`. It runs every two seconds during startup and every 30 seconds after the first success. Three consecutive failures after startup mark the container unhealthy. Check `docker compose ps`, `docker compose stats` and `docker compose logs --tail 30 console`. The probe checks HTTP responsiveness only. Sign in and open a review to check database access.

## Keep the database

The container runs as UID and GID 10001 with a read-only root filesystem. Compose mounts the named volume `console-data` at `/data`. The image sets `ANTI_SLOP_DB` to `/data/console.sqlite3`. Restrict access to the Docker host and volume. Anyone who controls the database can issue owner keys.

Run `docker compose stop` before backing up the whole volume. Protect backups like the database. Restart with `docker compose up -d --wait`. Keep the same Compose project name so it finds the volume on the next run. [Removing volumes](https://docs.docker.com/reference/cli/docker/compose/down/) with `docker compose down --volumes` deletes the database.

## Recover owner access

If you lose the owner key, run the following on the host. Use the existing team name.

```sh
docker compose stop
docker compose run --rm console recover 'Team name'
docker compose up -d --wait
```

Save the new owner key. Sign in and revoke the lost key. Recovery leaves existing keys active until you revoke them.
