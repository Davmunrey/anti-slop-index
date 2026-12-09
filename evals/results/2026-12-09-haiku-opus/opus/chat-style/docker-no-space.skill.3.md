Free disk space for Docker, starting with the build cache:

```
docker system df
docker builder prune
```

`docker system df` shows how much space images, containers, local volumes and build cache take. `docker builder prune` deletes dangling build cache; add `-a` to delete all unused build cache. Then build again.

If that is not enough, run `docker system prune -a`. It deletes stopped containers, unused networks, the build cache and every image that no container uses, so images you still need will be pulled or rebuilt. Do not add `--volumes` unless you are sure no unused volume holds data you want: deleted volume data cannot be recovered.

If the build still fails after pruning:

- Docker Desktop keeps everything inside a virtual disk with its own size limit, so your Mac or PC can have free space while Docker does not. On a Mac, raise the limit under Settings > Resources.
- On Linux, run `df -h /var/lib/docker`. If the host disk itself is full, free space outside Docker.
- If `df -h` shows free space, run `df -i /var/lib/docker`. Running out of inodes gives the same error.
