That error means Docker's storage (or the build's disk) is full. Start by seeing what is using the space, then clean up.

**1. Check usage**

```
docker system df
df -h
```

`docker system df` shows how much space images, containers, volumes and build cache take. `df -h` shows whether the host disk itself is full.

**2. Clean up unused data**

```
docker system prune
```

This removes stopped containers, unused networks, dangling images and dangling build cache. For more space:

```
docker builder prune -a     # all build cache
docker image prune -a       # all images not used by a container
docker volume prune         # unused volumes (check first, this deletes data)
```

Or all at once, including unused volumes:

```
docker system prune -a --volumes
```

Be careful with the volume options. Volumes can hold database data you want to keep.

**3. If it still fails**

- **Docker Desktop (Mac/Windows):** the virtual disk has a size limit. Raise it under Settings > Resources > Disk image size, or use "Clean / Purge data" if you can afford to lose everything.
- **Linux:** check that `/var/lib/docker` is on a partition with enough room. Large logs are a common culprit, so look at `/var/lib/docker/containers/*/*-json.log` and set log rotation (`max-size` and `max-file`) in `daemon.json`.
- **Inodes:** `df -i` can show you are out of inodes even when space is free. Pruning helps here too.
- **CI runners:** the runner's disk is small. Prune at the start of the job or use a larger runner.

**4. Prevent it**

- Add a `.dockerignore` so large directories like `node_modules`, `.git` and build output stay out of the build context.
- Use multi-stage builds and smaller base images.
- Combine `RUN` steps and clear package caches in the same layer.
