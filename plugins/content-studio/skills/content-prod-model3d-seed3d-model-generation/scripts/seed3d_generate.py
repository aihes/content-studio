#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path
from typing import Any


MODEL = "bytedance/doubao-seed3d"
CREATE_URL = "https://router.shengsuanyun.com/api/v1/tasks/generations"
DEFAULT_ENV_FILE = Path("~/.config/content-studio/shengsuanyun.env").expanduser()
SKILL_ROOT = Path(__file__).resolve().parents[1]


def load_env_file(path: Path) -> None:
    if not path.exists():
        return
    for raw in path.read_text().splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        if key.strip() and key.strip() not in os.environ:
            os.environ[key.strip()] = value.strip().strip('"').strip("'")


def get_api_key() -> str:
    key = os.environ.get("SSY_API_KEY") or os.environ.get("SHENGSUANYUN_API_KEY")
    if not key:
        raise SystemExit("Missing SSY_API_KEY or SHENGSUANYUN_API_KEY")
    return key


def request_json(url: str, key: str, method: str = "GET", data: Any | None = None, timeout: int = 90) -> tuple[int, Any]:
    body = json.dumps(data, ensure_ascii=False).encode("utf-8") if data is not None else None
    headers = {"Authorization": f"Bearer {key}"}
    if body is not None:
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.status, json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        text = exc.read().decode("utf-8", "ignore")
        try:
            return exc.code, json.loads(text)
        except Exception:
            return exc.code, {"raw": text[:2000]}


def response_data(obj: Any) -> dict[str, Any]:
    if not isinstance(obj, dict):
        return {}
    if isinstance(obj.get("data"), dict):
        return obj["data"]
    if isinstance(obj.get("response"), dict):
        return response_data(obj["response"])
    return {}


def redact_signed_urls(obj: Any) -> Any:
    if isinstance(obj, dict):
        return {key: redact_signed_urls(value) for key, value in obj.items()}
    if isinstance(obj, list):
        return [redact_signed_urls(value) for value in obj]
    if isinstance(obj, str) and re.match(r"https?://", obj):
        parsed = urllib.parse.urlsplit(obj)
        return urllib.parse.urlunsplit((parsed.scheme, parsed.netloc, parsed.path, "REDACTED", ""))
    return obj


def write_log(path: Path, http_status: int, response: Any) -> None:
    path.write_text(json.dumps({"http_status": http_status, "response": redact_signed_urls(response)}, ensure_ascii=False, indent=2))


def collect_urls(obj: Any) -> list[str]:
    urls: list[str] = []

    def walk(value: Any) -> None:
        if isinstance(value, dict):
            for nested in value.values():
                walk(nested)
        elif isinstance(value, list):
            for nested in value:
                walk(nested)
        elif isinstance(value, str) and re.match(r"https?://", value):
            urls.append(value)

    walk(obj)
    return urls


def choose_model_url(urls: list[str]) -> str | None:
    for suffix in (".zip", ".glb"):
        for url in urls:
            if suffix in urllib.parse.urlsplit(url).path.lower():
                return url
    return None


def upload_local_image(path: Path, dry_run: bool, uploader: str | None) -> str:
    if dry_run:
        return "https://dry-run.invalid/seed3d-input.png"
    resolved = uploader or os.environ.get("CONTENT_STUDIO_IMAGE_UPLOADER") or shutil.which("content-studio-image-upload")
    if not resolved or not Path(resolved).expanduser().exists():
        raise SystemExit(
            "A local image requires --uploader, CONTENT_STUDIO_IMAGE_UPLOADER, "
            "or content-studio-image-upload on PATH. You can also pass a public HTTPS URL."
        )
    process = subprocess.run(
        [sys.executable, str(Path(resolved).expanduser()), str(path)],
        check=True,
        capture_output=True,
        text=True,
    )
    urls = re.findall(r"https?://\S+", process.stdout)
    if not urls:
        raise SystemExit("OSS uploader completed but returned no public HTTPS URL")
    return urls[-1].strip()


def find_blender(explicit: str | None) -> str:
    candidates = [
        explicit,
        os.environ.get("BLENDER_BIN"),
        shutil.which("blender"),
        "/Applications/Blender.app/Contents/MacOS/Blender",
    ]
    for candidate in candidates:
        if candidate and Path(candidate).exists():
            return str(Path(candidate))
    raise SystemExit("Blender not found. Pass --blender or set BLENDER_BIN")


def safe_extract_zip(archive: Path, destination: Path) -> None:
    destination.mkdir(parents=True, exist_ok=True)
    root = destination.resolve()
    with zipfile.ZipFile(archive) as zipped:
        for member in zipped.infolist():
            target = (destination / member.filename).resolve()
            if root not in target.parents and target != root:
                raise SystemExit(f"Unsafe ZIP member: {member.filename}")
        zipped.extractall(destination)


def locate_glb(root: Path) -> Path:
    preferred = root / "pbr" / "mesh_textured_pbr.glb"
    if preferred.exists():
        return preferred
    candidates = sorted(root.rglob("*.glb"))
    if not candidates:
        raise SystemExit(f"No GLB found under {root}")
    return candidates[0]


def download_result(url: str, raw_dir: Path, model_dir: Path, name: str) -> tuple[Path, Path | None]:
    suffix = Path(urllib.parse.urlsplit(url).path).suffix.lower()
    if suffix not in {".zip", ".glb"}:
        raise SystemExit(f"Unsupported Seed3D result: {suffix or 'no extension'}")
    downloaded = raw_dir / f"{name}-seed3d{suffix}"
    urllib.request.urlretrieve(url, downloaded)
    canonical = model_dir / "pbr" / "mesh_textured_pbr.glb"
    canonical.parent.mkdir(parents=True, exist_ok=True)
    if suffix == ".zip":
        extracted = model_dir
        safe_extract_zip(downloaded, extracted)
        source = locate_glb(extracted)
        if source.resolve() != canonical.resolve():
            shutil.copy2(source, canonical)
        return canonical, downloaded
    shutil.copy2(downloaded, canonical)
    return canonical, None


def inspect_glb(path: Path) -> dict[str, Any]:
    header = path.read_bytes()[:4]
    return {
        "exists": path.exists(),
        "size_bytes": path.stat().st_size,
        "glb_magic_valid": header == b"glTF",
    }


def run_blender(blender: str, script: Path, args: list[str]) -> str:
    process = subprocess.run([blender, "-b", "--python", str(script), "--", *args], check=True, capture_output=True, text=True)
    output = "\n".join(part for part in (process.stdout, process.stderr) if part)
    if "Traceback (most recent call last)" in output:
        raise RuntimeError(f"Blender script failed despite exit code 0:\n{output[-4000:]}")
    return output


def require_nonempty(path: Path, label: str) -> None:
    if not path.is_file() or path.stat().st_size == 0:
        raise RuntimeError(f"{label} was not created: {path}")


def ffprobe(path: Path) -> dict[str, Any]:
    process = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration,size", "-show_entries", "stream=codec_name,codec_type,width,height,r_frame_rate", "-of", "json", str(path)],
        check=True,
        capture_output=True,
        text=True,
    )
    return json.loads(process.stdout)


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate a Seed3D PBR model and prepare Blender-ready deliverables.")
    parser.add_argument("input", help="Local image path or public HTTPS image URL")
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--name", default="seed3d-model")
    parser.add_argument("--subdivision", choices=["low", "medium", "high"], default="medium")
    parser.add_argument("--height", type=float, default=1.8)
    parser.add_argument("--prepare-blender", action="store_true")
    parser.add_argument("--preview", action="store_true")
    parser.add_argument("--blender")
    parser.add_argument("--env-file", default=str(DEFAULT_ENV_FILE))
    parser.add_argument("--uploader", help="Executable Python uploader for local images; must print a public HTTPS URL")
    parser.add_argument("--poll-interval", type=float, default=10.0)
    parser.add_argument("--max-wait", type=float, default=1200.0)
    parser.add_argument("--dry-run", action="store_true", help="Prepare directories and payload without uploading or submitting a paid task")
    parser.add_argument("--existing-result", help="Existing Seed3D ZIP or GLB; skip upload and paid generation")
    args = parser.parse_args()

    output = Path(args.output_dir).expanduser().resolve()
    input_dir, logs, raw, model_dir = [output / part for part in ("input", "logs", "raw", "model")]
    ready, preview_dir = output / "ready-to-use", output / "preview"
    for directory in (input_dir, logs, raw, model_dir, ready, preview_dir):
        directory.mkdir(parents=True, exist_ok=True)

    input_value = args.input
    local_input = Path(input_value).expanduser()
    if local_input.exists():
        copied = input_dir / local_input.name
        if local_input.resolve() != copied.resolve():
            shutil.copy2(local_input, copied)
        image_url = upload_local_image(local_input, args.dry_run or bool(args.existing_result), args.uploader)
    elif re.match(r"https://", input_value):
        image_url = input_value
    else:
        raise SystemExit("Input must be an existing local image or a public HTTPS URL")

    payload = {
        "model": MODEL,
        "image": image_url,
        "prompt": f"--subdivisionlevel {args.subdivision} --fileformat glb",
    }
    (logs / "request.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2))

    result: dict[str, Any] = {
        "ok": False,
        "dry_run": args.dry_run,
        "model": MODEL,
        "input": input_value,
        "output_dir": str(output),
        "payload": payload,
    }

    if args.dry_run and not args.existing_result:
        result["ok"] = True
        (output / "result.json").write_text(json.dumps(result, ensure_ascii=False, indent=2))
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return

    if args.existing_result:
        existing = Path(args.existing_result).expanduser().resolve()
        if not existing.exists():
            raise SystemExit(f"Existing result not found: {existing}")
        if existing.suffix.lower() == ".zip":
            copied_zip = raw / f"{args.name}-seed3d.zip"
            shutil.copy2(existing, copied_zip)
            safe_extract_zip(copied_zip, model_dir)
            glb = locate_glb(model_dir)
            canonical = model_dir / "pbr" / "mesh_textured_pbr.glb"
            canonical.parent.mkdir(parents=True, exist_ok=True)
            if glb.resolve() != canonical.resolve():
                shutil.copy2(glb, canonical)
            glb = canonical
        elif existing.suffix.lower() == ".glb":
            glb = model_dir / "pbr" / "mesh_textured_pbr.glb"
            glb.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(existing, glb)
        else:
            raise SystemExit("--existing-result must be a ZIP or GLB")
        result.update({"status": "EXISTING_RESULT", "model_path": str(glb)})
    else:
        load_env_file(Path(args.env_file).expanduser())
        key = get_api_key()
        http_status, created = request_json(CREATE_URL, key, method="POST", data=payload)
        write_log(logs / "create-response.json", http_status, created)
        data = response_data(created)
        identifier = data.get("task_id") or data.get("request_id")
        status = data.get("status")
        if not identifier:
            raise SystemExit(f"Seed3D create failed: HTTP {http_status}")
        latest = created
        started = time.time()
        while str(status or "").upper() not in {"COMPLETED", "SUCCEEDED", "SUCCESS", "FAILED", "ERROR", "CANCELED", "CANCELLED"}:
            if time.time() - started > args.max_wait:
                raise SystemExit(f"Timed out waiting for Seed3D after {args.max_wait}s")
            time.sleep(args.poll_interval)
            poll_status, latest = request_json(f"{CREATE_URL}/{identifier}", key)
            write_log(logs / "latest-response.json", poll_status, latest)
            data = response_data(latest)
            status = data.get("status")
            print(json.dumps({"status": status, "progress": data.get("progress"), "task_id": data.get("task_id")}, ensure_ascii=False))
        if str(status).upper() not in {"COMPLETED", "SUCCEEDED", "SUCCESS"}:
            message = json.dumps(redact_signed_urls(latest), ensure_ascii=False)
            if "timeout while fetching resource" in message.lower():
                raise SystemExit("Seed3D could not fetch the image URL. Re-host it on mainland-reachable HTTPS OSS; do not resubmit this URL.")
            raise SystemExit(f"Seed3D task failed with status {status}")
        url = choose_model_url(collect_urls(latest))
        if not url:
            raise SystemExit("Seed3D succeeded but returned no ZIP or GLB URL")
        glb, archive = download_result(url, raw, model_dir, args.name)
        result.update({"status": status, "request_id": response_data(created).get("request_id"), "task_id": data.get("task_id"), "model_path": str(glb)})
        if archive:
            result["archive_path"] = str(archive)

    validation = {"raw_glb": inspect_glb(glb)}
    blender = None
    if args.prepare_blender or args.preview:
        blender = find_blender(args.blender)
    if args.prepare_blender:
        stdout = run_blender(
            blender,
            SKILL_ROOT / "scripts" / "prepare_seed3d_asset.py",
            [str(glb), str(ready), args.name, str(args.height)],
        )
        blend = ready / f"{args.name}-ready.blend"
        compatible = ready / f"{args.name}-compatible.glb"
        require_nonempty(blend, "Blender asset")
        require_nonempty(compatible, "Compatible GLB")
        result.update({"blend_path": str(blend), "compatible_glb_path": str(compatible)})
        validation["compatible_glb"] = inspect_glb(compatible)
        validation["prepare_stdout_tail"] = stdout.strip().splitlines()[-8:]
    if args.preview:
        preview_source = Path(result.get("compatible_glb_path", str(glb)))
        stdout = run_blender(
            blender,
            SKILL_ROOT / "scripts" / "render_seed3d_preview.py",
            [str(preview_source), str(preview_dir), args.name],
        )
        turntable = preview_dir / f"{args.name}-turntable.mp4"
        contact = preview_dir / f"{args.name}-contact-sheet.png"
        require_nonempty(turntable, "Turntable preview")
        require_nonempty(contact, "Contact sheet")
        result.update({"turntable_path": str(turntable), "contact_sheet_path": str(contact), "keyframes_dir": str(preview_dir / "keyframes")})
        validation["turntable"] = ffprobe(turntable)
        validation["preview_stdout_tail"] = stdout.strip().splitlines()[-8:]

    result["validation"] = validation
    result["ok"] = all(item.get("exists") and item.get("glb_magic_valid") for key, item in validation.items() if key.endswith("glb"))
    (output / "result.json").write_text(json.dumps(result, ensure_ascii=False, indent=2))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if not result["ok"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
