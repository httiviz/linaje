#!/bin/sh
# Instala Linaje en Linux o Mac. / Installs Linaje on Linux or Mac.
#   curl -fsSL https://raw.githubusercontent.com/httiviz/linaje/main/instalar.sh | sh
# LINAJE_EN=/otra/carpeta cambia dónde queda; LINAJE_VERSION=v0.3.0 elige una versión.
set -eu

# Todo adentro de una función: si la descarga de este archivo se corta por la mitad, no corre nada.
instalar() {
repo="${LINAJE_REPO:-httiviz/linaje}"
destino="${LINAJE_EN:-$HOME/.local/bin}"
version="${LINAJE_VERSION:-latest}"

case "${LC_ALL:-${LC_MESSAGES:-${LANG:-}}}" in es*) es=1 ;; *) es= ;; esac
decir() { if [ -n "$es" ]; then printf '%s\n' "$1"; else printf '%s\n' "$2"; fi; }
fallar() { decir "$1" "$2" >&2; exit 1; }

case "$(uname -s) $(uname -m)" in
  "Linux x86_64") para=linux-x86_64 ;;
  "Linux aarch64" | "Linux arm64") para=linux-arm64 ;;
  "Darwin arm64") para=macos-arm64 ;;
  *) fallar "No hay un Linaje listo para $(uname -s) $(uname -m)." "There is no ready-made Linaje for $(uname -s) $(uname -m)." ;;
esac

if [ "$version" = latest ]; then base="https://github.com/$repo/releases/latest/download"
else base="https://github.com/$repo/releases/download/$version"; fi
temp="$(mktemp -d)"
trap 'rm -rf "$temp"' EXIT

bajar() {
  if command -v curl > /dev/null; then curl -fsSL "$1" -o "$2"; else wget -qO "$2" "$1"; fi \
    || fallar "No pude bajar $1" "Could not download $1"
}
paquete="linaje-$para.tar.gz"
bajar "$base/$paquete" "$temp/$paquete"
bajar "$base/SHA256SUMS.txt" "$temp/SHA256SUMS.txt"

cd "$temp"
esperada="$(awk -v p="$paquete" '$2 == p { print $1 }' SHA256SUMS.txt)"
if command -v sha256sum > /dev/null; then real="$(sha256sum "$paquete")"; else real="$(shasum -a 256 "$paquete")"; fi
[ -n "$esperada" ] && [ "${real%% *}" = "$esperada" ] || fallar "La descarga llegó dañada: probá de nuevo." "The download is damaged: try again."

tar -xzf "$paquete"
"./linaje-$para/linaje" --help > /dev/null || fallar "Linaje no arranca en este sistema. En Linux necesita glibc 2.34 o más nueva (Ubuntu 22.04, Debian 12); en Mac, macOS 15." \
  "Linaje does not start on this system. On Linux it needs glibc 2.34 or newer (Ubuntu 22.04, Debian 12); on Mac, macOS 15."
mkdir -p "$destino"
# Con mv y no cp: si Linaje está abierto, no se le pisa el archivo.
cp "linaje-$para/linaje" "$destino/.linaje-nuevo"
chmod 755 "$destino/.linaje-nuevo"
mv -f "$destino/.linaje-nuevo" "$destino/linaje"

decir "Linaje quedó en $destino/linaje" "Linaje is in $destino/linaje"
case ":$PATH:" in
  *":$destino:"*) decir "Escribí: linaje" "Type: linaje" ;;
  *) decir "Falta agregar $destino al PATH. Se hace una sola vez:" "Add $destino to your PATH. You only do it once:"
     case "${SHELL:-}" in
       */fish) printf '  fish_add_path "%s"\n' "$destino" ;;
       */zsh) printf '  echo '\''export PATH="%s:$PATH"'\'' >> ~/.zshrc\n' "$destino" ;;
       *) printf '  echo '\''export PATH="%s:$PATH"'\'' >> ~/.bashrc\n' "$destino" ;;
     esac
     decir "Después abrí otra terminal y escribí: linaje" "Then open another terminal and type: linaje" ;;
esac
}
instalar
