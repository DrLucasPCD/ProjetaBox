import argparse
import struct
import zipfile
import zlib
from pathlib import Path


UPSTREAM_PACKAGE = "com.xstreaming"
PACKAGE = "com.projetabox"
VERSION_CODE = 5
VERSION_NAME = "v1.0.4"
ICONS = {"u3": 48, "SD": 72, "jy": 96, "D2": 144, "CG": 192}


def replace_once(data, old, new):
    if len(old) != len(new) or data.count(old) != 1:
        raise ValueError(f"Recurso inesperado no APK de base: {old!r}")
    return data.replace(old, new, 1)


def utf16_pool_string(text):
    return struct.pack("<H", len(text)) + text.encode("utf-16le") + b"\0\0"


def utf8_pool_string(text):
    return bytes([len(text), len(text)]) + text.encode("ascii") + b"\0"


def update_version_code(data):
    # Android binary XML stores android:versionCode in the root element attributes.
    version_code_id = 0x0101021B
    offset = 8
    resource_ids = ()
    while offset < len(data):
        chunk_type, header_size, chunk_size = struct.unpack_from("<HHI", data, offset)
        if not header_size <= chunk_size <= len(data) - offset or header_size < 8:
            break
        if chunk_type == 0x0180:
            resource_ids = tuple(
                value for (value,) in struct.iter_unpack(
                    "<I", data[offset + header_size:offset + chunk_size]
                )
            )
        if chunk_type == 0x0102:
            start, size, count = struct.unpack_from("<HHH", data, offset + 24)
            for index in range(count):
                attr = offset + 16 + start + index * size
                name = struct.unpack_from("<I", data, attr + 4)[0]
                if name < len(resource_ids) and resource_ids[name] == version_code_id:
                    value_type, value = struct.unpack_from("<BI", data, attr + 15)
                    if value_type != 0x10 or value != 1:
                        break
                    return data[:attr + 16] + struct.pack("<I", VERSION_CODE) + data[attr + 20:]
            break
        offset += chunk_size
    raise ValueError("versionCode inesperado no APK de base")


def update_manifest(data):
    for suffix in ("", ".provider", ".fileprovider", ".androidx-startup"):
        data = replace_once(
            data,
            utf16_pool_string(UPSTREAM_PACKAGE + suffix),
            utf16_pool_string(PACKAGE + suffix),
        )
    data = replace_once(data, utf16_pool_string("2.12.1"), utf16_pool_string(VERSION_NAME))
    return update_version_code(data)


def rename_resources(data):
    data = replace_once(
        data, utf8_pool_string("XStreaming"), utf8_pool_string("ProjetaBox")
    )
    return replace_once(
        data,
        UPSTREAM_PACKAGE.encode("utf-16le").ljust(256, b"\0"),
        PACKAGE.encode("utf-16le").ljust(256, b"\0"),
    )


def disable_telemetry(path):
    text = path.read_text(encoding="utf-8")
    removed = [
        line for line in text.splitlines(keepends=True)
        if line.lstrip().startswith("invoke-static ")
        and "Lcom/umeng/commonsdk/UMConfigure;" in line
    ]
    methods = {line.partition(";->")[2].partition("(")[0] for line in removed}
    if len(removed) != 2 or methods != {"preInit", "init"}:
        raise ValueError("Chamadas de telemetria inesperadas no APK de base")
    for line in removed:
        text = text.replace(line, "", 1)
    path.write_text(text, encoding="utf-8")


def add_exit_report_method(path):
    text = path.read_text(encoding="utf-8")
    if "getProcessExitReport(" in text:
        raise ValueError("O módulo já contém o método do histórico de fechamentos")
    method = """
.method public getProcessExitReport()Ljava/lang/String;
    .locals 1
    .annotation runtime Lcom/facebook/react/bridge/ReactMethod;
        isBlockingSynchronousMethod = true
    .end annotation

    iget-object v0, p0, Lcom/xstreaming/FullScreenManager;->reactContext:Lcom/facebook/react/bridge/ReactApplicationContext;
    invoke-static {v0}, Lcom/xstreaming/ProjetaBoxExitInfo;->read(Landroid/content/Context;)Ljava/lang/String;
    move-result-object v0
    return-object v0
.end method
"""
    path.write_text(text + "\n" + method, encoding="utf-8")


def patch_playback_and_updates(root):
    def insert(path, marker, addition, before=False):
        file = root / path
        text = file.read_text(encoding="utf-8")
        if text.count(marker) != 1 or addition in text:
            raise ValueError(f"Código inesperado no módulo {path}")
        replacement = addition + marker if before else marker + addition
        file.write_text(text.replace(marker, replacement), encoding="utf-8")

    audio_call = (
        "    invoke-static {{{register}}}, "
        "Lcom/xstreaming/ProjetaBoxAudioBuffer;->tune(Landroid/media/AudioTrack;)V\n\n"
    )
    insert(
        "webrtc/WebRtcAudioHook.smali",
        "    new-instance v3, Lcom/xstreaming/webrtc/DelegatingAudioTrack;\n",
        audio_call.format(register="v2"),
        before=True,
    )
    insert(
        "nano/NanoRustBridge.smali",
        "    invoke-virtual {v6}, Landroid/media/AudioTrack;->play()V\n",
        audio_call.format(register="v6"),
        before=True,
    )
    insert(
        "UpdateManagerModule.smali",
        "    invoke-direct {p0, p2, v9}, Lcom/xstreaming/UpdateManagerModule;->downloadFile(Ljava/lang/String;Ljava/io/File;)V\n",
        "\n    iget-object v2, p0, Lcom/xstreaming/UpdateManagerModule;->reactContext:Lcom/facebook/react/bridge/ReactApplicationContext;\n"
        "\n    invoke-static {v2, v9}, Lcom/xstreaming/ProjetaBoxUpdate;->verify(Landroid/content/Context;Ljava/io/File;)V\n",
    )


def png_chunk(kind, data):
    return (
        struct.pack(">I", len(data)) + kind + data
        + struct.pack(">I", zlib.crc32(kind + data))
    )


def icon(size):
    def pixel(x, y):
        background = (13, 27, 33)
        mint = (123, 235, 198)
        screen = 0.19 <= x <= 0.81 and 0.24 <= y <= 0.68
        inner_screen = 0.235 <= x <= 0.765 and 0.285 <= y <= 0.635
        stand = (0.475 <= x <= 0.525 and 0.68 <= y <= 0.755
                 or 0.38 <= x <= 0.62 and 0.745 <= y <= 0.79)
        arrow = (0.41 <= x <= 0.63 and abs(y - 0.46) <= (0.63 - x) * 0.7)
        if screen and not inner_screen or stand or arrow:
            return mint
        if inner_screen:
            return (26, 53, 63)
        return background

    rows = bytearray()
    for y in range(size):
        rows.append(0)
        for x in range(size):
            colors = [
                pixel((x + dx) / size, (y + dy) / size)
                for dy in (0.25, 0.75) for dx in (0.25, 0.75)
            ]
            rows.extend(round(sum(values) / len(values)) for values in zip(*colors))
    return (
        b"\x89PNG\r\n\x1a\n"
        + png_chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0))
        + png_chunk(b"IDAT", zlib.compress(rows, 9))
        + png_chunk(b"IEND", b"")
    )


def write_apk(base, bytecode, dex, diagnostics_dex, output):
    replacements = {
        "assets/index.android.bundle": bytecode.read_bytes(),
        "classes2.dex": dex.read_bytes(),
        **{f"res/{name}.png": icon(size) for name, size in ICONS.items()},
    }
    with zipfile.ZipFile(base) as source, zipfile.ZipFile(output, "w") as target:
        source_files = set(source.namelist())
        if not replacements.keys() <= source_files or "classes3.dex" in source_files:
            raise ValueError("O APK de base não contém todos os recursos esperados")
        for item in source.infolist():
            name = item.filename
            if name.upper() == "META-INF/MANIFEST.MF" or (
                name.startswith("META-INF/")
                and name.upper().endswith((".SF", ".RSA", ".DSA", ".EC"))
            ):
                continue
            data = replacements[name] if name in replacements else source.read(item)
            if name == "AndroidManifest.xml":
                data = update_manifest(data)
            elif name == "resources.arsc":
                data = rename_resources(data)
            item.extra = b""
            target.writestr(item, data)
        target.writestr("classes3.dex", diagnostics_dex.read_bytes(), zipfile.ZIP_DEFLATED)
        target.write(Path(__file__).with_name("projetabox-home.jpg"), "assets/projetabox-home.jpg")


def main():
    parser = argparse.ArgumentParser()
    subcommands = parser.add_subparsers(dest="command", required=True)
    telemetry = subcommands.add_parser("desativar-telemetria")
    telemetry.add_argument("smali", type=Path)
    diagnostics = subcommands.add_parser("adicionar-diagnostico")
    diagnostics.add_argument("smali", type=Path)
    playback_updates = subcommands.add_parser("preparar-audio-atualizacoes")
    playback_updates.add_argument("smali_root", type=Path)
    package = subcommands.add_parser("montar")
    for arg in ("base", "bytecode", "dex", "diagnostics_dex", "output"):
        package.add_argument(arg, type=Path)
    args = parser.parse_args()
    if args.command == "desativar-telemetria":
        disable_telemetry(args.smali)
    elif args.command == "adicionar-diagnostico":
        add_exit_report_method(args.smali)
    elif args.command == "preparar-audio-atualizacoes":
        patch_playback_and_updates(args.smali_root)
    else:
        write_apk(args.base, args.bytecode, args.dex, args.diagnostics_dex, args.output)


if __name__ == "__main__":
    main()
