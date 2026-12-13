## Find what moved on a page

1. Capture the same screen before and after the patch. Match the data, viewport, browser, fonts and zoom. Start with PNGs to avoid compression noise.
2. Open [Compare screenshots](https://davmunrey.github.io/anti-slop-index/reports/#screenshots). Load **Before** and **After**, move the divider and select **Highlight changes**. Try the same image on both sides first. Expect zero changed pixels.
3. Check what the user can do where the pixels changed. If a button moved, tab to it at phone width and activate it. A screenshot cannot show whether the handler still works.

If the viewer rejects an image, check both dimensions. Both images need the same width and height. Each can be up to 8 MiB, 4 million pixels and 4,096 pixels per side. **Clear images** removes both captures from the tab.

For repeatable checks, the [PNG comparison guide](https://github.com/Davmunrey/anti-slop-index/blob/main/examples/pr-review/visual.md) covers the command line and static PR captures. Static captures disable JavaScript and network access. Test live behavior separately.

## Check the export limit over HTTP

A free account may export 100 rows. Changing `<=` to `<` rejects a valid request. The [request file](https://github.com/Davmunrey/anti-slop-index/blob/main/integrations/runtime/requests.json) covers 99, 100 and 101 rows on the free plan, plus 120 on the paid plan.

From the [checkout](https://github.com/Davmunrey/anti-slop-index/wiki/Getting-started), run the simulator with Node.js. Success is silent with exit code 0.

```sh
node integrations/runtime/test.cjs
```

For real HTTP requests, use a disposable Linux worker with a local Docker Engine, reviewed code and no sensitive data.

```sh
docker build -t local-review .
image=$(docker image inspect local-review --format '{{.Id}}')
node integrations/runtime/test.cjs "$image"
```

In the JSON, request 2 should show `regression` with HTTP 422 in one direction and `fixed` with 201 in the other. The remaining requests should pass. If no JSON appears, check that the image ID was supplied.

The [runtime comparison](https://github.com/Davmunrey/anti-slop-index/blob/main/integrations/runtime/README.md) runs each service in a separate container. Both containers share the host kernel. The automatic PR review never starts a proposed service.
