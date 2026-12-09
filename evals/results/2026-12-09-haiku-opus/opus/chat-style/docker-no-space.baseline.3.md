Docker has run out of disk space for images, build cache or containers. Usually the fix is to clean up what Docker has accumulated.

**1. See what's using space**

```bash
docker system df
```

This shows how much space images, containers, volumes and build cache take, and how much is reclaimable.

**2. Clean up, from safest to most aggressive**

```bash
docker builder prune          # build cache (often the biggest culprit)
docker container prune        # stopped containers
docker image prune            # dangling (untagged) images
docker image prune -a         # all images not used by a container
docker system prune           # stopped containers, unused networks, dangling images, build cache
```

Be careful with volumes:

```bash
docker volume prune
```

This deletes data in unused volumes, such as a local database. Only run it if you know you don't need that data.

**3. If you're on Docker Desktop (Mac or Windows)**

Docker runs inside a VM with a fixed-size virtual disk, so your host can have plenty of free space while Docker is full. Go to Settings > Resources and increase the disk image size, or use "Clean / Purge data" under Troubleshoot if you're fine starting from scratch.

**4. If you're on Linux**

Check the host disk:

```bash
df -h /var/lib/docker
```

If that partition is small, you can move Docker's storage to a bigger disk by setting `"data-root"` in `/etc/docker/daemon.json` and restarting Docker.

**5. Check your build itself**

- Add a `.dockerignore` so you're not sending `node_modules`, `.git`, datasets or build output as build context.
- Clean up in the same `RUN` layer that creates temporary files, for example `apt-get install ... && rm -rf /var/lib/apt/lists/*`.
- Use multi-stage builds so build tools don't end up in the final image.

**6. In CI**

Hosted runners have limited disk. Prune before the build, or remove large preinstalled tools you don't need.

Start with `docker system df` and `docker builder prune`; that fixes it most of the time.
