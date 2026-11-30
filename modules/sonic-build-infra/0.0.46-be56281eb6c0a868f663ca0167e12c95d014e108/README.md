# SONiC build infrastructure 0.0.46

This release uses [sonic-net/sonic-build-infra at `be56281e`](https://github.com/sonic-net/sonic-build-infra/commit/be56281eb6c0a868f663ca0167e12c95d014e108) for the Trixie toolchain, pinned package inputs and DEB writer used by the VS installer. The five WPA manuals used by the SGML tool tests come from the buildimage gitlink in sonic-net/sonic-wpa-supplicant. Their SHA-256 checksums are unchanged.

The registered and installed MODULE both request rules_go 0.65.0.sonic.3 so standalone kernel consumers resolve the same version as sonic-buildimage. The official Go publication includes the module build-info fixes used by the VS image. [Upstream rules_go registration](https://github.com/sonic-net/sonic-bazel-registry/tree/fc0d6d892f0fd667bc1d7e7d11dd5982c5692f05/modules/rules_go/0.65.0.sonic.3)
