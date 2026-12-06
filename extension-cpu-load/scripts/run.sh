#!/usr/bin/env bash
set -euo pipefail
package_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
output="${1:-$package_dir/results/run_$(date -u +%Y%m%d_%H%M%S)}"
image='wcventure/period@sha256:8f47d8b9148f2db579627842026e722d0f205ddeab13e70ee41a8df3dbd59fbc'
test "$(docker info --format '{{.NCPU}}')" = 4 || {
  echo 'Configure the Linux Docker backend with exactly four CPUs before running. See README.'; exit 2;
}
mkdir -p "$output"
output="$(cd -- "$output" && pwd)"
docker run --rm --privileged -e LC_ALL=C.UTF-8 -e LANG=C.UTF-8 \
  --mount "type=bind,source=$package_dir,target=/package,readonly" \
  --mount "type=bind,source=$output,target=/evidence" \
  "$image" bash /package/scripts/run_inside.sh
echo "Saved measurement records to $output"
