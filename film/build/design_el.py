"""Voice-design round for the narrator: ElevenLabs text-to-voice previews from a briefs file, transcribed back.

    op run --env-file=$HOME/projects/studio/tools/elevenlabs.env.op -- \
        python3 film/build/design_el.py film/vo/design-el/briefs-round4.json [--yes]

The briefs file holds date, why, text, model_id, seed and a "briefs" map of stem -> description (or {"description": ...}). Writes
<stem>-<n>.mp3 and <stem>-<n>.stt.json beside it, and design-round<N>.json in the same shape as the earlier rounds.
"""
import base64
import json
import os
import re
import sys
import urllib.error
import urllib.request
import uuid
from pathlib import Path

API = "https://api.elevenlabs.io/v1"


def key():
    k = os.environ.get("ELEVENLABS_API_KEY")
    if not k:
        sys.exit("ELEVENLABS_API_KEY is not set: run under op run with the studio's tools/elevenlabs.env.op")
    return k


def post_json(path, body):
    req = urllib.request.Request(f"{API}{path}", data=json.dumps(body).encode(), method="POST",
                                 headers={"xi-api-key": key(), "Content-Type": "application/json"})
    return send(req)


def post_form(path, fields, file_field, file_path):
    b = uuid.uuid4().hex
    parts = []
    for k, v in fields.items():
        parts.append(f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
    parts.append(f'--{b}\r\nContent-Disposition: form-data; name="{file_field}"; filename="{file_path.name}"\r\n'
                 f'Content-Type: audio/mpeg\r\n\r\n'.encode() + file_path.read_bytes() + b"\r\n")
    parts.append(f"--{b}--\r\n".encode())
    req = urllib.request.Request(f"{API}{path}", data=b"".join(parts), method="POST",
                                 headers={"xi-api-key": key(), "Content-Type": f"multipart/form-data; boundary={b}"})
    return send(req)


def send(req):
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        sys.exit(f"ElevenLabs {e.code}: {e.read().decode(errors='replace')[:500]}")


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    src = Path(sys.argv[1])
    cfg = json.loads(src.read_text())
    m = re.search(r"round(\d+)", src.name)
    if not m:
        sys.exit("briefs file name must carry its round number, e.g. briefs-round4.json")
    out = src.parent / f"design-round{m.group(1)}.json"
    if out.exists():
        sys.exit(f"{out.name} exists: a round is never overwritten")
    chars = len(cfg["text"]) * len(cfg["briefs"])
    print(f"{len(cfg['briefs'])} briefs x '{cfg['model_id']}' seed {cfg['seed']}: about {chars} characters of preview text")
    if "--yes" not in sys.argv:
        print("not sent: add --yes to spend them")
        return
    log = {k: cfg[k] for k in ("date", "why", "text", "model_id", "seed")}
    log.update({"language": "en", "route": "ElevenLabs API /v1/text-to-voice/design (film/vo/design_el.py)",
                "briefs": {}, "previews": {}})
    for stem, brief in cfg["briefs"].items():
        desc = brief["description"] if isinstance(brief, dict) else brief
        res = post_json("/text-to-voice/design", {"voice_description": desc, "model_id": cfg["model_id"],
                                                  "text": cfg["text"], "seed": cfg["seed"]})
        log["briefs"][stem] = {"description": desc}
        for i, p in enumerate(res["previews"], 1):
            mp3 = src.parent / f"{stem}-{i}.mp3"
            mp3.write_bytes(base64.b64decode(p["audio_base_64"]))
            stt = post_form("/speech-to-text", {"model_id": "scribe_v2"}, "file", mp3)
            (src.parent / f"{stem}-{i}.stt.json").write_text(json.dumps(stt, indent=1, ensure_ascii=False) + "\n")
            log["previews"][mp3.name] = {"generated_voice_id": p["generated_voice_id"],
                                         "duration": p.get("duration_secs"), "heard": stt.get("text", "")}
            print(f"{mp3.name}  {p.get('duration_secs')}s  heard: {stt.get('text', '')}")
    out.write_text(json.dumps(log, indent=1, ensure_ascii=False) + "\n")
    print("wrote", out)


if __name__ == "__main__":
    main()
