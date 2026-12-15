# Runpod facts

From docs.runpod.io on 2026-12-15. Prices and flags change, so read the page again before spending.

## Commands

| Purpose | Command | Cost |
|---|---|---|
| List everything, including stopped Pods | `runpodctl pod list --all` | free |
| Details and SSH info | `runpodctl pod get <pod-id>` | free |
| Logs | `runpodctl pod logs <pod-id>` | free |
| Create | `runpodctl pod create ...` | **starts billing: needs approval** |
| Start a stopped Pod | `runpodctl pod start <pod-id>` | **starts billing: needs approval** |
| Stop | `runpodctl pod stop <pod-id>` | ends compute billing, storage continues |
| Delete | `runpodctl pod delete <pod-id>` | **destroys data: needs approval** |

Useful `create` flags: `--image`, `--template-id`, `--gpu-id`, `--gpu-count` (default 1),
`--container-disk-in-gb` (default 20), `--volume-in-gb`, `--volume-mount-path` (default `/workspace`),
`--network-volume-id`, `--min-cuda-version`, `--cloud-type` (default `SECURE`).

## Billing and data

- Compute and storage are billed by the second, with no data transfer fees.
- Container disk: $0.10/GB/month while running. **Erased on stop.**
- Volume disk (`/workspace`): $0.10/GB/month running, **$0.20/GB/month stopped**. Kept until the Pod is deleted.
- Network volume: billed hourly and independent of the Pod. Read its current price on the storage page.
- At a zero balance, Pods without a network volume are terminated and their data is lost.
- A restarted Pod may land on another machine or get no GPU.
- A Pod can stop itself: **Lifecycle > Stop automatically** in the console, or `stopAt` in the v2 API.

## Access

- Basic SSH goes through a proxy and does not support SCP or SFTP. `rsync` and `scp` need a Pod with a public IP
  and TCP port 22 exposed.
- Store tokens as Runpod secrets and refer to them as `{{ RUNPOD_SECRET_name }}` in the Pod's environment variables.

## Pages

- https://docs.runpod.io/runpodctl/reference/runpodctl-pod.md
- https://docs.runpod.io/pods/pod-lifecycle.md
- https://docs.runpod.io/pods/pricing.md
- https://docs.runpod.io/pods/storage/types.md
- https://docs.runpod.io/pods/storage/transfer-files.md
- https://docs.runpod.io/pods/templates/secrets.md
