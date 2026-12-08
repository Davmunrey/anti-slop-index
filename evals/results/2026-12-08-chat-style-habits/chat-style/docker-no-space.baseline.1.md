Docker is out of disk space, usually from accumulated images, stopped containers, volumes and build cache. Here's how to deal with it.

**1. See what's using space**

```
docker system df
```

**2. Clean up unused data**

```
docker system prune
```

This removes stopped containers, unused networks, dangling images and dangling build cache. For more:

```
docker system prune -a          # also removes all unused images
docker builder prune            # build cache only (add -a for all of it)
docker volume prune             # unused volumes (check first, this deletes data)
```

Be careful with volumes: if a database lives in one, pruning can delete it.

**3. Check the host disk**

Run `df -h`. If `/var/lib/docker` is on a full partition, free space there or move Docker's data directory to a bigger disk.

**4. Docker Desktop (Mac/Windows)**

Docker runs inside a VM with a fixed disk image size. Go to Settings > Resources and raise the disk image limit, or use "Clean / Purge data". Pruning alone may not shrink the file until you do this.

**5. Prevent it from coming back**

- Add a `.dockerignore` so large folders such as `node_modules`, `.git` and build output aren't sent in the build context.
- Use multi-stage builds and combine `RUN` steps, clearing package caches in the same layer (for example `apt-get clean && rm -rf /var/lib/apt/lists/*`).
- Prune regularly in CI, or use `docker builder prune --filter until=72h`.

If it still fails after pruning, share the output of `docker system df` and `df -h` and I can help narrow it down.
