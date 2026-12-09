The disk Docker writes to is full. That's usually old images and build cache piling up, but it can also be a size limit or a build that's bigger than it needs to be. Work through these in order.

**1. See where the space went**

```bash
df -h               # is the host disk, or Docker's partition, full?
docker system df    # how much Docker's images, containers, volumes and cache use
```

**2. Free the space Docker is holding**

Build cache is often the biggest item:

```bash
docker builder prune      # unused build cache
docker image prune -a     # images not used by any container
docker container prune    # stopped containers
```

Or all at once with `docker system prune -a`. That removes stopped containers, unused networks, every image no container is using, and the build cache, so your next build has to pull base images again.

Be careful with volumes. `docker volume prune` can delete database data and other things you meant to keep, so look at `docker volume ls` first.

**3. On Docker Desktop (Mac or Windows)**

Docker runs inside a virtual machine with its own disk size limit, so it can run out of space while your computer still has plenty. Prune as above, or raise the limit under Settings > Resources (the disk image size or disk usage limit setting, depending on your version).

**4. On Linux, if `/var/lib/docker` sits on a small partition**

Point Docker at a bigger disk. Set `"data-root": "/path/on/bigger/disk"` in `/etc/docker/daemon.json` and restart Docker. Images in the old location don't move automatically.

**5. If the build itself is too big**

- **Large build context.** `COPY . .` sends the whole folder, including `node_modules`, `.git` and any data files. Add a `.dockerignore`.
- **Files deleted in a later step.** If one `RUN` downloads a large file and a later `RUN` deletes it, the earlier layer still holds it. Download, use and clean up in the same `RUN`, or use a multi-stage build.
- **Out of inodes, not bytes.** Lots of small files can use up the inodes while space remains, and the error message is the same. Check with `df -i`.

**In CI**, hosted runners have limited disk. Prune between builds, or remove preinstalled tools you don't need before the build starts.

If it still fails, paste the output of `df -h` and `docker system df` and tell me your OS, and I can help pin it down.
