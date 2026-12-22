#!/usr/bin/env bash
# Compila Mapache para Windows en un Ubuntu 24.04 limpio. Cada paso acabado deja una marca en
# $W/hecho, asi que se puede volver a lanzar y sigue donde se quedo. Licencia MPL 2.0.
set -eo pipefail
DISCO=/work; W=/home/mapache  # clang-cl toma las rutas que empiezan por /w como una opcion
 ZEN_TAG=1.27.1b; ZEN_COMMIT=74e8945911ee5bbbda32d31e25c6ca128751d024
if [ "$(id -u)" = 0 ]; then
  export DEBIAN_FRONTEND=noninteractive
  if [ ! -f /raiz-lista ]; then
    apt-get -o Acquire::Retries=3 update -q
    apt-get -o Acquire::Retries=3 install -y -q sudo git curl ca-certificates xz-utils file openssl perl procps python3 python3-pip python3-venv python3-dev \
      python3-requests python3-toml dos2unix yasm nasm build-essential m4 uuid uuid-dev lld llvm clang autoconf automake bison cabextract cmake flex gawk \
      gcc-multilib jq libbz2-dev libexpat1-dev libffi-dev libssl-dev libtool libxml2-dev msitools ninja-build p7zip-full pkg-config rsync unzip zip \
      zlib1g-dev zstd aria2 libnss3-tools libgtk-3-dev libdbus-1-dev libdrm-dev libasound2-dev libpulse-dev libx11-xcb-dev libxt-dev
    mkdir -p "$W"
    id mapache 2>/dev/null || useradd -m -d "$W/home" -s /bin/bash mapache
    echo 'mapache ALL=(ALL) NOPASSWD:ALL' > /etc/sudoers.d/mapache
    touch /raiz-lista
  fi
  mkdir -p "$W"; mountpoint -q "$W" || mount --bind "$DISCO" "$W"
  chown mapache "$W"; install -d -o mapache "$W/home" "$W/hecho"
  exec sudo -u mapache -H bash "$0"
fi
export HOME=$W/home CI=true SURFER_COMPAT=x86_64 SURFER_PLATFORM=win32 CARGO_INCREMENTAL=0 TMPDIR=$W/tmp PATH="$W/node/bin:$W/home/.cargo/bin:$PATH"
mkdir -p "$TMPDIR"; cd "$W"
paso() { local n=$1; shift; [ -f "hecho/$n" ] && return; echo "=== $(date +%T) $n"; ( set -exo pipefail; "$@" ); touch "hecho/$n"; }

codigo() {
  git config --global user.name mapache-build; git config --global user.email mapache-build@users.noreply.github.com
  rm -rf mapache zen
  git clone -q --depth 1 https://github.com/mindrapeofficial-wq/mapache-browser.git mapache
  git clone -q --depth 1 --branch $ZEN_TAG https://github.com/zen-browser/desktop.git zen
  test "$(git -C zen rev-parse HEAD)" = $ZEN_COMMIT
}
node_() {
  V=$(curl -fsSL "https://nodejs.org/dist/latest-v$(tr -dc 0-9. < zen/.nvmrc).x/SHASUMS256.txt" | grep linux-x64.tar.xz)
  F=${V##* }; R=${F#node-}; R=${R%%-*}
  curl -fsSL -o "$TMPDIR/$F" "https://nodejs.org/dist/$R/$F"; (cd "$TMPDIR" && echo "$V" | sha256sum -c)
  rm -rf node; mkdir node; tar xJf "$TMPDIR/$F" -C node --strip-components 1
}
fuente() { python3 -m venv venv; venv/bin/pip install -q pillow==12.0.0; venv/bin/python mapache/aplicar.py fuente zen; }
rust() {
  R=$(sed -n 's/^channel *= *"\(.*\)"/\1/p' zen/rust-toolchain.toml)
  curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh -s -- -y --profile minimal --default-toolchain "$R"
  rustup target add x86_64-pc-windows-msvc
}
firefox() { cd zen; npm ci; npm run surfer -- ci --brand release --display-version $ZEN_TAG; npm run download; }
wine() {
  rm -rf ~/win-cross; mkdir -p ~/win-cross
  aria2c -q https://firefox-ci-tc.services.mozilla.com/api/index/v1/task/gecko.cache.level-3.toolchains.v3.linux64-wine.latest/artifacts/public/build/wine.tar.zst -d "$TMPDIR" -o wine.tar.zst --allow-overwrite=true
  tar --zstd -xf "$TMPDIR/wine.tar.zst" -C ~/win-cross
}
visualstudio() {
  cd zen/engine; rm -rf ~/win-cross/vs2026; ./mach python --virtualenv build taskcluster/scripts/misc/get_vs.py build/vs/vs2026.yaml ~/win-cross/vs2026
  chmod -R +x ~/win-cross/vs2026
}
importar() { cd zen; sh scripts/fetch-site-search-dump.sh; npm run import -- --verbose; ../venv/bin/python ../mapache/aplicar.py motor .; }
herramientas() {
  cd zen; npm run bootstrap
  echo "export LIB=\"$(cd ~/.mozbuild/clang/lib/clang/*/lib/windows && pwd)\"" >> configs/common/mozconfig
  V=$(cat build/windows/.windows-rs-version)
  curl -fsSL --retry 3 "https://static.crates.io/crates/windows/windows-$V.crate" | tar xz -C engine
  test -f "engine/windows-$V/Cargo.toml"
  echo "export MOZ_WINDOWS_RS_DIR=$PWD/engine/windows-$V" >> configs/common/mozconfig
  echo 'ac_add_options --disable-clang-plugin' > mozconfig
  dos2unix -q configs/windows/mozconfig
}
idiomas() { cd zen; sh scripts/download-language-packs.sh > ../idiomas.log 2>&1 || { tail -50 ../idiomas.log; exit 1; }; }
compilar() { cd zen; [ -f ../hecho/cert ] || { bash scripts/mar_sign.sh -i; touch ../hecho/cert; }; ulimit -n 4096; npm run build; }
empaquetar() {
  cd zen
  # bloqueador de anuncios incluido: el manifiesto de Firefox ya empaqueta distribution/*
  for d in engine/obj-*/dist/bin; do install -Dm644 -t "$d/distribution/extensions" ../mapache/complementos/*.xpi; done
  npm run package; ls -la dist; mkdir -p ../salida
  unzip -l dist/mapache-*.win64.zip | grep -q 'distribution/extensions/uBlock0' || { echo "falta el bloqueador en el paquete"; exit 1; }
  cp dist/mapache-*.win64.zip ../salida/mapache-windows.zip; cp dist/mapache.installer.exe ../salida/mapache-instalador.exe
  cd ../salida; sha256sum * > SHA256SUMS
}
# lo que no depende entre si va a la vez
juntos() { local p ps=() mal=0; for p in "$@"; do paso "$p" "$p" & ps+=($!); done; for p in "${ps[@]}"; do wait "$p" || mal=1; done; return $mal; }
paso codigo codigo; juntos node_ fuente rust; juntos firefox wine; paso visualstudio visualstudio
paso importar importar; juntos herramientas idiomas
export ZEN_CROSS_COMPILING=1 ZEN_GA_DISABLE_PGO=1 ZEN_RELEASE=1
paso compilar compilar; paso empaquetar empaquetar
echo "=== $(date +%T) TERMINADO"; cat salida/SHA256SUMS; df -h "$W"
