Free the space Docker is using for build cache, images and containers, starting with what is safe to lose.

1. See what is using the space: `docker system df`
2. Remove the build cache: `docker builder prune -a`. No data is lost; the next build is just slower.
3. Remove stopped containers, unused networks and dangling images: `docker system prune`
4. If that is not enough, remove every image no container uses: `docker image prune -a`. You will have to pull or rebuild them.

Do not add `--volumes` to any prune command unless you know the volumes hold nothing you need. It deletes the data in every volume not attached to a container, such as a local database.

If the build still runs out of space after pruning:
- On Docker Desktop (Mac or Windows), the limit is the size of Docker's virtual disk, not the free space on your machine. Raise the disk limit under Settings > Resources.
- On Linux, find the partition Docker writes to with `docker info --format '{{.DockerRootDir}}'`, then check it with `df -h <that path>`. Free space on that partition or move Docker's data directory to a larger one.
