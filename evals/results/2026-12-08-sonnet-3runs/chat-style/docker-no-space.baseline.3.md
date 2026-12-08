Docker is out of disk space, usually because old images, stopped containers, volumes and build cache have piled up. Here is how to deal with it.

**1. See what is using space**

```
docker system df
```

**2. Clean up**

Start gentle and escalate:

```
docker builder prune        # build cache
docker image prune -a       # unused images
docker container prune      # stopped containers
docker volume prune         # unused volumes (check first, this deletes data)
```

Or all at once (not volumes by default):

```
docker system prune -a
```

Add `--volumes` only if you are sure no volume holds data you need.

**3. If it still fails**

- Check the host disk with `df -h`. The problem may be the host filesystem, not Docker itself. On Linux, look at `/var/lib/docker`.
- On Docker Desktop (Mac/Windows), the VM has a fixed disk image size. Increase it in Settings > Resources > Disk image size, or prune and then use "Clean / Purge data".
- Large log files can also fill the disk. Check `/var/lib/docker/containers/*/*-json.log` and set log rotation (`max-size`, `max-file`) in the daemon config.
- Reduce build size: add a `.dockerignore`, use multi-stage builds, and combine `RUN` steps that install and then clean up packages.

If you tell me your OS and the output of `docker system df` and `df -h`, I can be more specific.
