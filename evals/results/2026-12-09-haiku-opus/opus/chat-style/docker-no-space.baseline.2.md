That error almost always means Docker's own storage is full of old images, build cache, stopped containers and volumes. It usually isn't your actual disk. Here's how to fix it, roughly in order.

**1. See what's using the space**

```bash
docker system df
```

This shows space used by images, containers, local volumes and build cache, and how much of each can be reclaimed.

**2. Clean up**

Start with the safe options:

```bash
docker builder prune          # build cache, often the biggest culprit
docker image prune            # dangling (untagged) images
docker container prune        # stopped containers
```

For a more thorough cleanup:

```bash
docker system prune -a
```

That removes all stopped containers, unused networks, every image not used by a running container, and the build cache. You'll have to pull or rebuild images afterwards.

Volumes are not removed unless you ask:

```bash
docker volume prune           # or: docker system prune -a --volumes
```

Be careful with volumes. They can hold database data you care about, so check `docker volume ls` first.

**3. If you're on Docker Desktop (Mac or Windows)**

Docker runs inside a VM with a fixed-size virtual disk, so you can hit this even when your real disk has plenty of free space.

- Go to **Settings → Resources → Advanced** (or **Disk image size**) and increase the limit.
- Run the prune commands above too, since the VM disk fills up the same way.

**4. If you're on Linux**

Check whether the host disk itself is full:

```bash
df -h /var/lib/docker
```

If it is, clear space on that partition, or move Docker's data directory to a larger disk by setting `"data-root"` in `/etc/docker/daemon.json`.

**5. Stop it coming back**

- Add a `.dockerignore` so you don't send `node_modules`, `.git`, build output or large data files into the build context.
- Clean up in the same `RUN` layer you created the mess in, for example `apt-get install ... && rm -rf /var/lib/apt/lists/*`.
- Use multi-stage builds so build tools don't end up in the final image.
- Run `docker builder prune` now and then, or cap the cache with `docker builder prune --keep-storage 10GB`.

**CI runners**

If this is happening in CI (GitHub Actions, for example), the runner has limited disk space. Prune at the start of the job, or free space by removing preinstalled toolchains you don't need.

If none of this helps, paste the output of `docker system df` and `df -h` and tell me your OS, and I can narrow it down.
