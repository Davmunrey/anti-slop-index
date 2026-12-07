That error means Docker's storage (or the disk it lives on) is full. Here is how to fix it, starting with the most common cause.

**1. See what's using space**
```
docker system df
```

**2. Clean up unused data**
```
docker system prune          # stopped containers, dangling images, unused networks, build cache
docker builder prune         # build cache only
docker image prune -a        # all unused images (not just dangling)
docker volume prune          # unused volumes (check first: this deletes data)
```
Add `-f` to skip the confirmation prompt. Be careful with `volume prune` if any volumes hold data you need.

**3. Check the host disk**
```
df -h
```
If `/var/lib/docker` (Linux) is on a small or full partition, free up space elsewhere or move Docker's data directory to a bigger disk (`data-root` in `/etc/docker/daemon.json`).

**4. Docker Desktop (Mac/Windows)**
Docker runs in a VM with a fixed disk image size. Open Docker Desktop, go to Settings, then Resources, and increase the disk image size. Pruning also helps, and on some versions you may need to reclaim space afterward.

**5. Reduce build usage**
- Add a `.dockerignore` so large folders (`node_modules`, `.git`, build output) aren't sent as build context.
- Use multi-stage builds and smaller base images.
- Combine `RUN` steps and clean package caches in the same layer (for example `apt-get clean && rm -rf /var/lib/apt/lists/*`).

If it still fails after pruning, check for inode exhaustion with `df -i`, which can cause the same error even when disk space looks free.
