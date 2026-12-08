Docker has filled the disk it uses for images, containers, volumes and build cache. Start by checking what's using the space, then clean up.

1. See usage:
```
docker system df
df -h
```

2. Remove unused data, safest first:
```
docker builder prune        # build cache
docker image prune -a       # images not used by any container
docker container prune      # stopped containers
docker volume prune         # volumes not used by any container
```
Or all at once with `docker system prune -a --volumes`. Be careful with the volume options: that deletes data in unused volumes, including database volumes for containers that are currently stopped.

3. If the host disk itself is full (`df -h` shows 100%), free space there: old logs, `/var/lib/docker` on Linux, large files elsewhere. Container logs can grow large; check `/var/lib/docker/containers/*/*-json.log`, and consider setting log rotation in the daemon config.

4. On Docker Desktop (Mac or Windows), Docker uses a fixed-size virtual disk. Pruning helps, and you can raise the disk image size in Settings > Resources.

5. If it happens during one particular build, check the Dockerfile for things that bloat layers: large files copied in, missing `.dockerignore` (so `node_modules` or `.git` get copied), or package caches not cleaned in the same `RUN` step.

If you share the output of `docker system df`, I can tell you where the space is going.
