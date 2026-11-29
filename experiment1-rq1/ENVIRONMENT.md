# RQ1 Reproduction Environment

Snapshot date: 2026-11-22 (Asia/Shanghai)

## Host

- CPU: AMD Ryzen 9 8945HS, 8 physical cores / 16 logical processors
- Physical memory: 16,422,060,032 bytes (approximately 15.3 GiB)
- Host OS: Windows build 22621.3958, version 22H2
- Docker Desktop: 4.99.0 (build 245822)
- Docker Engine: 29.9.3
- Docker backend: Linux containers on WSL2
- WSL2 kernel: `6.18.40.1-microsoft-standard-WSL2`
- Docker resources visible to containers: 16 CPUs, 7,953,010,688 bytes memory
- Storage driver: `overlayfs`

## Container

- Image tag used to obtain the image: `wcventure/period:stable`
- Pinned image digest: `sha256:8f47d8b9148f2db579627842026e722d0f205ddeab13e70ee41a8df3dbd59fbc`
- Image creation time: 2022-01-17T02:55:03Z
- Image OS: Ubuntu 18.04.5 LTS (Bionic)
- Container kernel: host WSL2 kernel shown above
- GCC: 7.5.0
- Clang/LLVM: 10.0.0
- Python: 3.6.9
- PERIOD commit embedded in the image: `b6f72a7b06d01ffa7114b640312873ec2578a5ea`
- Repository reference used while preparing the scripts: `cb8deb9a176e5bb292d70d46557dd61dc0e98069`

The image commit and the separately recorded repository reference are not identical. Results in this directory were produced by the pinned image commit; this difference is therefore recorded as a reproduction deviation rather than hidden.

## RQ1 Parameters

- Benchmark subset: 8 SCTBench programs listed in `subjects/rq1_subjects.tsv`
- Modes: Period (`run_PDS.py`) and Serial (`scripts/run_Serial.py`)
- Bug-depth bound: 3
- Schedule budget: 10,000 per subject and mode
- Per-invocation timeout: 480 seconds
- Independent repetitions: 3
- Container privilege: `--privileged`, required by the scheduler
