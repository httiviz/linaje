#!/bin/sh
# Prueba instalar.sh con un paquete recién armado, sin publicar nada.
# Uso: sh pruebas/instalador.sh paquete/linaje-linux-x86_64.tar.gz
set -eu
paquete="$(cd "$(dirname "$1")" && pwd)/$(basename "$1")"
aca="$(cd "$(dirname "$0")/.." && pwd)"
temp="$(mktemp -d)"
trap 'rm -rf "$temp"' EXIT
mkdir "$temp/publicado" "$temp/falso" "$temp/casa"
cp "$paquete" "$temp/publicado/"
huella() { if command -v sha256sum > /dev/null; then sha256sum "$1"; else shasum -a 256 "$1"; fi; }
(cd "$temp/publicado" && huella "$(basename "$paquete")" > SHA256SUMS.txt)
# Un curl que en vez de ir a GitHub trae lo que está en la carpeta: curl -fsSL DIRECCION -o ARCHIVO
printf '#!/bin/sh\ncase "$2" in https://github.com/httiviz/linaje/releases/*) ;; *) exit 9 ;; esac\ncp "%s/${2##*/}" "$4"\n' "$temp/publicado" > "$temp/falso/curl"
chmod +x "$temp/falso/curl"
correr() { env HOME="$temp/casa" SHELL=/bin/bash LANG="${1:-es_PY.UTF-8}" LC_ALL= PATH="$temp/falso:$PATH" sh < "$aca/instalar.sh"; }
mal() { echo "MAL   $1"; exit 1; }

correr > "$temp/dijo"
"$temp/casa/.local/bin/linaje" --help > /dev/null || mal "no quedó instalado"
grep -q "Falta agregar .*/.local/bin al PATH" "$temp/dijo" || mal "no dice cómo agregarlo al PATH"
echo "bien  instala"

correr en_US.UTF-8 | grep -q "Linaje is in" || mal "no habla inglés"
echo "bien  se actualiza encima, y en inglés"

rm "$temp/casa/.local/bin/linaje"
printf 'x' >> "$temp/publicado/$(basename "$paquete")"
if correr > "$temp/dijo" 2>&1; then mal "aceptó una descarga dañada"; fi
grep -q "La descarga llegó dañada" "$temp/dijo" || mal "no explica qué pasó"
[ ! -e "$temp/casa/.local/bin/linaje" ] || mal "instaló una descarga dañada"
echo "bien  rechaza una descarga dañada"

head -c 1500 "$aca/instalar.sh" | env HOME="$temp/casa" PATH="$temp/falso:$PATH" sh > /dev/null 2>&1 || true
[ ! -e "$temp/casa/.local" ] || [ -z "$(ls "$temp/casa/.local/bin")" ] || mal "corrió a medias"
echo "bien  si el instalador llega cortado, no hace nada"
