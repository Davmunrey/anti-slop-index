This means the disk that holds Docker's data is full. Most often it is old images, stopped containers, volumes and build cache. Here is how to fix it.

**1. See what is using space**

```
docker system df
```

**2. Clean up**

Remove stopped containers, unused networks, dangling images and build cache:

```
docker system prune
```

To also remove all unused images (not just dangling ones):

```
docker system prune -a
```

Clear only the build cache:

```
docker builder prune
```

Unused volumes are not removed by default, because they can hold data. Check first, then remove them if you are sure:

```
docker volume ls
docker volume prune
```

**3. Check the host disk**

```
df -h
```

On Linux, Docker data is usually in `/var/lib/docker`. If that partition is small or full, free space elsewhere on it or move Docker's data root to a bigger disk (the `data-root` setting in `/etc/docker/daemon.json`).

**4. If you use Docker Desktop (Mac or Windows)**

Docker runs in a virtual disk with a fixed size limit. Open Settings, then Resources, and raise the disk image size. Pruning also helps, but the virtual disk file may not shrink on its own until you restart Docker Desktop or reset it.

**5. Reduce the problem in future**

- Add a `.dockerignore` so large folders such as `node_modules`, `.git` and build outputs are not sent to the build context.
- Use multi-stage builds and smaller base images.
- Combine `RUN` steps that install and then clean up packages (for example `apt-get install` followed by `rm -rf /var/lib/apt/lists/*` in the same layer).
- In CI, prune regularly.

If it still fails after pruning, share the output of `docker system df` and `df -h` and I can help narrow it down.
