"No space left on device" means Docker has run out of disk space. Start by seeing what is using it.

1. Check how much space Docker uses:
   `docker system df`

2. Remove unused data. This is safe for images, build cache and stopped containers:
   `docker system prune`
   To also remove the build cache:
   `docker builder prune`
   To remove unused images, not just dangling ones:
   `docker image prune -a`

3. Be careful with volumes. `docker volume prune` deletes volumes that no container uses, and that can include data you need. Check with `docker volume ls` first.

4. Check the host disk too, with `df -h`. On Docker Desktop, you can also increase the disk image size in the settings if the VM disk is full.

5. If this happens often, move Docker's data directory to a larger disk, or add a `.dockerignore` file so the build does not send large folders such as `node_modules` or `.git` into the context.

Run `docker system df` again after pruning to confirm the space came back.
