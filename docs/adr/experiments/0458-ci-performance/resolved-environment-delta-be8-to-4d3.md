The retained resolved Conda environments differ between the historical be8 generation and the new current-dev/4d3 paired diagnostic. This is a metadata-only comparison; no environment was installed or rerun.

Historical be8: **399 packages**, 33,405 bytes, SHA-256 `8900686a66efa163cfc1a2d319516aeab75c26de091e2b8079833e6dc351e22b`. New9e74/4d3: **389 packages**, 32,668 bytes, SHA-256 `dd5fa8f047192ee8dca8c8ed2c7cf12a5ec602d675a850eb1eb06fbd82ec2843`.

The delta contains **22 added**, **32 removed**, **49 version changes**, **12 build-only changes** and **0 URL-only changes**; 306 complete package identities are unchanged. `environment.yml` is byte-identical across the two revisions (SHA-256 `c2948772bfbe09677354f803d9ba79e4c78eb44c5916c98b8d58126832c0e4b7`).

All twelve declared direct package versions match exactly. Their recorded builds and URLs are also unchanged. Transitive identities change substantially, including Matplotlib/Arrow/Qt families and Boost builds; the complete package-name/version/build/URL deltas are in `resolved-environment-delta-be8-to-4d3.json`.

| Direct pin | Exact version | Build unchanged | URL unchanged |
|---|---|---|---|
| numpy | 1.26.4 | True | True |
| plotly | 6.3.0 | True | True |
| pytest | 8.4.2 | True | True |
| python | 3.12.14 | True | True |
| ruff | 0.15.2 | True | True |
| scipy | 1.17.1 | True | True |
| setuptools | 83.0.0 | True | True |
| spiceypy | 8.2.0 | True | True |
| streamlit | 1.49.1 | True | True |
| tudat-resources | 2.4 | True | True |
| tudatpy | 1.0.0 | True | True |
| uv | 0.12.9 | True | True |

Added package names: cyrus-sasl, double-conversion, libarrow-compute, libclang-cpp21.1, libclang-cpp22.1, libllvm21, libllvm22, libntlm, libopengl, libvulkan-loader, libxml2-16, libxslt, openldap, pyside6, qt6-main, wayland, xcb-util-cursor, xorg-libxcomposite, xorg-libxcursor, xorg-libxi, xorg-libxrandr, xorg-libxtst.

Removed package names: glib, glib-tools, gst-plugins-base, gstreamer, lame, libcap, libclang-cpp15, libflac, libllvm15, libllvm19, liblzma-devel, libogg, libopus, libsndfile, libsystemd0, libvorbis, mpg123, mysql-common, mysql-libs, nspr, nss, ply, pulseaudio-client, pyqt, pyqt5-sip, qt-main, sip, xorg-libxshmfence, xorg-xf86vidmodeproto, xz, xz-gpl-tools, xz-tools.

Version-changed package names: astropy-iers-data, aws-c-auth, aws-c-cal, aws-c-common, aws-c-compression, aws-c-event-stream, aws-c-http, aws-c-io, aws-c-mqtt, aws-c-s3, aws-checksums, aws-crt-cpp, aws-sdk-cpp, azure-core-cpp, azure-identity-cpp, azure-storage-blobs-cpp, azure-storage-common-cpp, azure-storage-files-datalake-cpp, brotli, brotli-bin, cairo, harfbuzz, icu, libabseil, libarrow, libarrow-acero, libarrow-dataset, libarrow-substrait, libbrotlicommon, libbrotlidec, libbrotlienc, libclang13, libgoogle-cloud, libgoogle-cloud-storage, libgrpc, libparquet, libpq, libprotobuf, libthrift, libutf8proc, libxkbcommon, libxml2, matplotlib, matplotlib-base, orc, protobuf, pyarrow, pyarrow-core, s2n.

Build-only changed package names: aws-c-sdkutils, boost-cpp, freetype, libboost, libboost-devel, libboost-headers, libfreetype, libfreetype6, libopentelemetry-cpp, libopentelemetry-cpp-headers, libre2-11, re2.

Historical be8 timings used a different resolved transitive environment. Do not attribute timing differences between that generation and4d3 solely to the CI patch. The new9e74/4d3 paired diagnostic has five byte-identical389-package manifests and is the applicable same-environment comparison. Metadata alone does not measure individual dependency timing effects or establish the solver/cache cause.

All five manifests inside the new paired diagnostic are byte-identical to the389-package reference. Both final full-CI runs must match this new identity in every portable/live lane. Historical be8 timing and qualification evidence remains labelled with its own source/environment generation.

The two lossless metadata inputs are retained as `resolved-conda-be8-reference.txt` and `resolved-conda-4d3-reference.txt`. Machine comparison SHA-256: `208256ce44dcc988c4b92aa8f026ce5ece5cabba8e56f3e0536928caa2807caf`.
