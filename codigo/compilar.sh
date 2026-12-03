#!/usr/bin/env bash
set -euo pipefail

codigo=$(cd -- "$(dirname -- "$0")" && pwd)
destino=${1:-"$codigo/../ProjetaBox.apk"}
build_tools=${PROJETABOX_BUILD_TOOLS:?Indique o diretório do Android SDK Build Tools 35 ou superior}
java=${JAVA_HOME:+"$JAVA_HOME/bin/"}java
javac=${JAVA_HOME:+"$JAVA_HOME/bin/"}javac
keytool=${JAVA_HOME:+"$JAVA_HOME/bin/"}keytool
work=$(mktemp -d "${TMPDIR:-/tmp}/projetabox-build.XXXXXX")
trap 'rm -rf -- "$work"' EXIT

case "$(uname -s)" in
  Darwin) hermes_platform=osx-bin ;;
  Linux) hermes_platform=linux64-bin ;;
  *) printf '%s\n' 'Use macOS ou Linux para compilar.' >&2; exit 1 ;;
esac

git -c advice.detachedHead=false clone --quiet --depth 1 --branch v2.12.1 \
  https://github.com/Geocld/XStreaming "$work/src"
test "$(git -C "$work/src" rev-parse HEAD)" = dfc3745beb185d60f0b491f3f051608a0d8d22c8
git -C "$work/src" apply "$codigo/projetabox.patch"

curl -fLsS -o "$work/base.apk" https://github.com/Geocld/XStreaming/releases/download/v2.12.1/XStreaming-2.12.1.apk
curl -fLsS -o "$work/apktool.jar" https://github.com/iBotPeaches/Apktool/releases/download/v3.0.3/apktool_3.0.3.jar
curl -fLsS -o "$work/platform.zip" https://dl.google.com/android/repository/platform-34-ext7_r03.zip
(
  cd -- "$work"
  printf '%s\n' \
    '45724c70bac4fbd3c52e5ba89e406274bceebd86fa475d49d988a6392cbb6e39  base.apk' \
    'dbf930b076c6b9be08d57c449cacefc3bdd6b71ebd59b3066fc0e1f5b14f9423  apktool.jar' \
    '16fdb74c55e59ae3ef52def135aec713508467bd56d7dabcd8c9be31fa8b20f3  platform.zip' \
    | shasum -a 256 -c -
)

(
  cd -- "$work/src"
  npx -y @yarnpkg/cli-dist@4.2.2 install --immutable
  npx -y -p node@22.16.0 -- node node_modules/react-native/cli.js bundle \
    --platform android --dev false --entry-file index.js --max-workers 4 \
    --bundle-output "$work/app.js" --assets-dest "$work/metro-assets"
  "node_modules/react-native/sdks/hermesc/$hermes_platform/hermesc" \
    -O -Wno-undefined-variable -emit-binary -out "$work/app.hbc" "$work/app.js"
)

"$java" -jar "$work/apktool.jar" d --no-res -j 4 -o "$work/decoded" "$work/base.apk"
python3 "$codigo/empacotar.py" desativar-telemetria \
  "$work/decoded/smali_classes2/com/xstreaming/MainApplication.smali"
python3 "$codigo/empacotar.py" adicionar-diagnostico \
  "$work/decoded/smali_classes2/com/xstreaming/FullScreenManager.smali"
python3 "$codigo/empacotar.py" preparar-audio-atualizacoes \
  "$work/decoded/smali_classes2/com/xstreaming"
"$java" -jar "$work/apktool.jar" b --no-apk -j 4 "$work/decoded"

unzip -p "$work/platform.zip" android-34/android.jar > "$work/android.jar"
mkdir -- "$work/diagnostico" "$work/diagnostico-dex"
"$javac" --release 8 -classpath "$work/android.jar" -d "$work/diagnostico" \
  "$work/src/android/app/src/main/java/com/xstreaming/ProjetaBoxExitInfo.java" \
  "$work/src/android/app/src/main/java/com/xstreaming/ProjetaBoxAudioBuffer.java" \
  "$work/src/android/app/src/main/java/com/xstreaming/ProjetaBoxUpdate.java"
"$build_tools/d8" --min-api 26 --lib "$work/android.jar" --output "$work/diagnostico-dex" \
  "$work/diagnostico/com/xstreaming/ProjetaBoxExitInfo.class" \
  "$work/diagnostico/com/xstreaming/ProjetaBoxAudioBuffer.class" \
  "$work/diagnostico/com/xstreaming/ProjetaBoxUpdate.class"

python3 "$codigo/empacotar.py" montar "$work/base.apk" "$work/app.hbc" \
  "$work/decoded/build/apk/classes2.dex" "$work/diagnostico-dex/classes.dex" "$work/unsigned.apk"
"$build_tools/zipalign" -P 16 -f 4 "$work/unsigned.apk" "$work/aligned.apk"

signing=${PROJETABOX_SIGNING_DIR:-"$HOME/.local/share/projetabox/signing"}
umask 077
mkdir -p -- "$signing"
if [[ ! -f "$signing/projetabox.p12" ]]; then
  openssl rand -hex 32 > "$signing/senha"
  "$keytool" -genkeypair -keystore "$signing/projetabox.p12" -storetype PKCS12 \
    -storepass:file "$signing/senha" -alias projetabox -dname 'CN=ProjetaBox' \
    -keyalg RSA -keysize 3072 -validity 9125
fi
"$build_tools/apksigner" sign --ks "$signing/projetabox.p12" --ks-key-alias projetabox \
  --ks-pass "file:$signing/senha" --v4-signing-enabled false \
  --out "$work/ProjetaBox.apk" "$work/aligned.apk"
"$build_tools/apksigner" verify --verbose "$work/ProjetaBox.apk"
"$build_tools/zipalign" -c -P 16 4 "$work/ProjetaBox.apk"
cp -- "$work/ProjetaBox.apk" "$destino"
chmod 644 "$destino"
