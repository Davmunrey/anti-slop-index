# Compare two HTTP services in disposable containers

Check the same requests against two revisions of a single Python service. A free account can export 100 contacts. An edit that changes `<=` to `<` would turn the response for exactly 100 from 201 into 422. The two neighbors and the paid example should stay the same.

## Run the four requests

Use a trusted checkout on a disposable Linux worker with Node 18+ and a local Docker Engine. From the project root, build the trusted image once. The ID selects that local image for both runs.

```sh
docker build -t local-review .
image=$(docker image inspect local-review --format '{{.Id}}')
node integrations/runtime/test.cjs "$image"
```

The test creates a broken copy in a temporary directory, checks both directions, then removes the copy. The CI package job runs it against the same image used by the console. An invocation without an image runs only the simulated checks.

## Compare your own revisions

Use a trusted image with Python on its path. Export the two regular Python files to a clean directory, keep the request file separate, and run from the trusted installation. Each service starts on `127.0.0.1:8080`. Use standard library code or dependencies installed in the trusted image. Nothing installs packages at run time.

```sh
node integrations/runtime/check.cjs "$image" before.py after.py integrations/runtime/requests.json
```

Supply one to sixteen ordered requests in the format of [requests.json](requests.json). GET and POST accept a simple absolute path and an expected status. POST accepts a JSON request body. Include `json` to check the entire JSON response. A missing `json` expectation means only the status counts. Use small synthetic values. Each input and checked response has a 64 KiB limit.

The report records the two source hashes, image ID, observed status codes and whether each body matched. It omits paths and payloads. A newly failed request is a regression. A previous failure can remain or pass. Exit 0 requires all candidate requests to pass, 1 means at least one failed, and 2 means the comparison could not finish. Check case numbers against your own request file.

## Execution limits

Each side runs once in its own container. Requests within one side share state. The client runs as a second user. Docker disables external networking, drops capabilities, sets a read-only root, limits memory and processes, and mounts only a staged copy of the selected file. Readiness has four seconds and each client operation has a one-second socket timeout. Docker calls time out after fifteen seconds. Teardown runs on errors too.

Only run reviewed programs and trusted images on an isolated worker without sensitive data. The program and test client share a container and kernel. This check offers no guarantee against hostile code. The automatic PR scanner never starts the proposed service. CI runs only the included example. Multi-service stacks, browser playback and database provisioning remain outside this check.
