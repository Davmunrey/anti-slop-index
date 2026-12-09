Free some disk space, then build again. Start by checking what Docker uses.

1. Run `docker system df` to see the space used by images, containers, volumes and build cache.
2. Run `docker system prune` to delete stopped containers, unused networks, dangling images and build cache. It asks you to confirm. Add `-a` to also delete every image that no container uses. The next build then downloads those images again.
3. Do not run `docker volume prune` unless you are sure. It deletes the data in volumes that no container uses.
4. Run `df -h` to check the free space on the host disk. If the host disk is full, free space there too, then build again.