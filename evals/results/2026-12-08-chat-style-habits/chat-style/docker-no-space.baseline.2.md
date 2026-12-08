That error means the disk (or the disk image Docker uses) is full. Here's how to find and free the space.

**1. See what Docker is using**

```
docker system df
```

This shows space used by images, containers, volumes and build cache.

**2. Clean up unused data**

```
docker system prune
```

This removes stopped containers, unused networks, dangling images and (in newer versions) dangling build cache. For more:

```
docker builder prune          # build cache
docker image prune -a         # all images not used by a container
docker volume prune           # volumes not used by any container
```

Be careful with `volume prune`: it deletes data in unused volumes, such as local databases. Check first with `docker volume ls`.

**3. Check the host disk too**

```
df -h
```

On Linux, look at `/var/lib/docker`. If it's on a small partition, you may need to move Docker's data directory to a bigger disk.

**4. Docker Desktop (Mac/Windows)**

Docker runs inside a virtual disk with a fixed size limit. Open Settings > Resources and raise the disk image size, or use "Clean / Purge data". Even if your computer has plenty of free space, this virtual disk can fill up.

**5. Reduce build size going forward**

- Add a `.dockerignore` so large folders like `node_modules` or `.git` aren't sent as build context.
- Use multi-stage builds and slim base images.
- Combine `RUN` steps and clean package caches in the same layer (for example `apt-get clean && rm -rf /var/lib/apt/lists/*`).

If it still fails after pruning, share the output of `docker system df` and `df -h` and I can help narrow it down.
