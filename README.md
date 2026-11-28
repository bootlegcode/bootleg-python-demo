# Bootleg Python Demo · Dispatch board

A small FastAPI + Jinja2 field station with local Tailwind CSS. Its image wraps Uvicorn with the released `ghcr.io/bootlegcode/bootleg-smuggler:v0.1.1` entrypoint. No Bootleg account required for the local tour.

## Two-minute tour

From this checkout run `docker compose up --build`. Open <http://localhost:8000>, edit `config/message.txt` on your laptop, then refresh. Compose mounts the directory and the server reads the file on every homepage request: no rebuild, process restart, file watcher, or CDN. Stop with `docker compose down`.

| Route | Try it |
| --- | --- |
| `/` | The current dispatch, rendered as escaped text |
| `/api/time` | One UTC instant as ISO 8601, HTTP date, Unix seconds, `american_date` (MM/DD/YYYY), and `everyone_else_date` (DD/MM/YYYY) |
| `/api/random` | A fresh integer from 1 through 100 inclusive |
| `/docs` | Interactive FastAPI explorer |

## Remote Kubernetes tour

Use a disposable namespace in a test context. Supply a registry path you can push to and the architecture of your nodes (e.g. `linux/arm64` instead of `linux/amd64`). The following deploys **one replica** so your browser and shell use the same pod. No ingress or public service is required.

```sh
kubectl config current-context
export IMAGE=your-registry.example/team/bootleg-python-demo:tour-1
export NS=bootleg-python-tour
docker buildx build --platform linux/amd64 -t "$IMAGE" --push .
kubectl create namespace "$NS"  # stop if it already exists; choose a fresh name
kubectl -n "$NS" create deployment dispatch --image="$IMAGE"
kubectl -n "$NS" rollout status deployment/dispatch
kubectl -n "$NS" port-forward deployment/dispatch 8000:8000
```

Open the same localhost URL. In another terminal with `NS` set, change the *running pod's* message:

```sh
printf '%s\n' 'Dispatch from the remote pod!' | kubectl -n "$NS" exec -i deployment/dispatch -- sh -c 'cat > /app/config/message.txt'
```

Refresh the homepage. This demonstrates runtime config loading, **not Bootleg file sync**. The edit is ephemeral and disappears on pod replacement. For managed configuration, mount a ConfigMap directory at `/app/config` (not a `subPath` file); projected changes are eventually delivered by Kubernetes, not instantaneous. `MESSAGE_FILE` can override the file path.

### Enable actual Bootleg presence

Provision a Secret named `dispatch-bootleg` in this namespace via your secret manager, with keys `BOOTLEG_PROJECT_ID`, `BOOTLEG_PROJECT_TOKEN`, and `BOOTLEG_API_URL` (your Bootleg web HTTPS origin). The pod needs outbound DNS and TLS/WebSocket connectivity to that origin. Never put tokens in the Docker build or commit them.

```sh
kubectl -n "$NS" set env deployment/dispatch --from=secret/dispatch-bootleg
kubectl -n "$NS" rollout status deployment/dispatch
```

Restart the port-forward after the rollout. Verify the homepage and APIs still work, then verify the pod hostname appears online in the intended Bootleg project's instance list. A working homepage alone is **not** proof of registration. Without credentials Smuggler simply runs Uvicorn. Clean up with `kubectl delete namespace "$NS"` **only for the dedicated namespace you created**.

## Releases

From a clean `main` matching `origin/main`, with `just`, `vinnie`, `python3`, and `uv` on PATH, run `just release` (patch), `just release minor`, or `just release major`. The recipe updates the Python project version and lockfile, creates the release commit, tags it with Vinnie, and pushes both atomically. Run this locally with Git push access.

GitHub Actions tests PRs and `main`. A new `vX.Y.Z` tag runs the same checks before publishing `ghcr.io/bootlegcode/bootleg-python-demo:vX.Y.Z` and `:latest` for Linux AMD64 and ARM64. Wait for publishing to finish before cutting another release. After the first publish, ensure the GHCR package visibility is public so customers can pull anonymously. Use the versioned image instead of building your own in the Kubernetes tour.

## Develop

With Python 3.13+ and uv, run `uv run --locked uvicorn main:app --reload` or `uv run --locked pytest -q`. Compiled CSS is checked in; after changing template classes or `styles.css`, rebuild it with `npm ci && npx tailwindcss -i styles.css -o static/site.css --minify`.
