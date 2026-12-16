"""Narration for the films: read every line with the voice in films.json "voice". Its "provider" picks the service:
"elevenlabs" (the current voice, designed and saved in the ElevenLabs account) or Hume's Octave (unset; the first
cut's voice, kept in "voice.hume"). design and save are Hume's; an ElevenLabs voice is designed and saved with the
studio's pinned ElevenLabs CLI (film/vo/design-el/ holds the briefs and previews).

Run under op run so the key never sits in a file:
    op run --env-file=$HOME/projects/studio/tools/elevenlabs.env.op -- python3 film/build/voice.py lines [p01 p10]
    op run --env-file=$HOME/projects/studio/tools/hume.env.op -- python3 film/build/voice.py <command>   (Hume)

Commands (each prints the characters it would send and stops unless --yes is given; characters are what Hume bills):
    design                  one candidate voice per "voice.variants" entry (shared "voice.design" + the variant), or
                            --n N from "voice.design" alone; reads "voice.audition"; writes film/vo/design/<label>.wav
                            and design.json (prompts, generation ids)
    save <generation_id>    save that candidate to the account's voice library as "voice.name"; records its id in
                            films.json
    lines [p01 p10]         read every narration line not yet read with the saved voice; writes
                            film/vo/<film>/<key>.wav and lines.json (text, generation id, duration, characters)

A line's key is a hash of its spoken text, the voice id and the acting direction (with ElevenLabs, also the model
and voice settings), so editing a line reads only that line again. film/vo/ is not committed (the reads are paid;
keep a copy).
"""
import base64
import hashlib
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import facts as F

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
VO = ROOT / "film/vo"
API = "https://api.hume.ai/v0/tts"


def post(url, body):
    key = os.environ.get("HUME_API_KEY")
    if not key:
        sys.exit("HUME_API_KEY is not set: run under op run with the studio's tools/hume.env.op")
    req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST",
                                 headers={"X-Hume-Api-Key": key, "Content-Type": "application/json"})
    for attempt in range(7):
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            # 429 is a per-minute request quota, not a character limit: wait and try again
            if e.code == 429 and attempt < 6:
                wait = 15 * (attempt + 1)
                print(f"  rate-limited by Hume; waiting {wait} s", flush=True)
                time.sleep(wait)
                continue
            sys.exit(f"Hume {e.code}: {e.read().decode(errors='replace')[:500]}")


def wav_of(gen):
    return base64.b64decode(gen["audio"])


def narration(cfg, film_id, facts):
    """Every spoken line of a film, in order: (key, spoken text). Lines are the captions' "say" (or "text")."""
    out, seen = [], set()
    for beat in cfg["films"][film_id]["beats"]:
        for c in beat.get("captions", []):
            for aspect in ("16x9", "9x16"):  # a line that differs by aspect is read once per wording
                say = c.get("say", c.get("text"))
                say = say.get(aspect) if isinstance(say, dict) else say
                if not say:
                    continue
                say = say.format(**facts)
                F.check_caption(say, facts)
                k = line_key(cfg, say)
                if k not in seen:
                    seen.add(k)
                    out.append((k, say))
    return out


def line_key(cfg, say):
    v = cfg["voice"]
    parts = [say, v.get("id"), v.get("acting", ""), v.get("speed", 1)]
    if v.get("provider") == "elevenlabs":  # appended, so the Hume reads keep their keys
        parts += [v.get("model_id"), v.get("settings", {})]
    return hashlib.sha1(json.dumps(parts, sort_keys=True).encode()).hexdigest()[:12]


def gate(chars, what):
    print(f"{what}: {chars} characters")
    if "--yes" not in sys.argv:
        print("not sent: add --yes to spend them")
        sys.exit(0)


def design(cfg):
    """One candidate per variant in "voice.variants" (the shared "voice.design" plus the variant's own line), or N
    candidates from "voice.design" alone when there are no variants."""
    v = cfg["voice"]
    variants = v.get("variants") or [{"label": str(k), "description": ""} for k in range(1, 1 + (int(sys.argv[sys.argv.index("--n") + 1]) if "--n" in sys.argv else 3))]
    gate(len(v["audition"]) * len(variants), f"design: {len(variants)} candidate voices reading the audition line")
    out = VO / "design"
    out.mkdir(parents=True, exist_ok=True)
    log = []
    for var in variants:
        prompt = " ".join(x for x in (var["description"], v["design"]) if x)
        # voice design (no voice given) needs Octave 1; voices designed there also work with Octave 2
        g = post(API, {"utterances": [{"text": v["audition"], "description": prompt}], "format": {"type": "wav"}, "version": "1"})["generations"][0]
        (out / f"{var['label']}.wav").write_bytes(wav_of(g))
        log.append({"label": var["label"], "prompt": prompt, "generation_id": g["generation_id"], "duration": g["duration"]})
        print(f"{var['label']}: film/vo/design/{var['label']}.wav ({g['duration']:.1f} s) generation {g['generation_id']}")
    (out / "design.json").write_text(json.dumps({"audition": v["audition"], "candidates": log}, indent=1) + "\n")


def save(cfg, gen_id):
    gate(0, f"save generation {gen_id} as \"{cfg['voice']['name']}\"")
    r = post(API + "/voices", {"generation_id": gen_id, "name": cfg["voice"]["name"]})
    cfg["voice"]["id"] = r["id"]
    (HERE / "films.json").write_text(json.dumps(cfg, indent=1, ensure_ascii=False) + "\n")
    print(f"saved voice {r['name']} ({r['provider']}) id {r['id']} into films.json")


def lines(cfg, ids):
    v = cfg["voice"]
    if not v.get("id"):
        sys.exit("no saved voice yet: run design, listen, then save <generation_id>")
    facts = F.build()
    todo = []
    for fid in ids:
        d = VO / fid
        for k, say in narration(cfg, fid, facts):
            if not (d / f"{k}.wav").exists():
                todo.append((fid, k, say))
    gate(sum(len(s) for *_, s in todo), f"lines: {len(todo)} to read")
    context = {}
    for fid, k, say in todo:
        d = VO / fid
        d.mkdir(parents=True, exist_ok=True)
        log_path = d / "lines.json"
        log = json.loads(log_path.read_text()) if log_path.exists() else {}
        utt = {"text": say, "voice": {"id": v["id"], "provider": "CUSTOM_VOICE"}}
        if v.get("acting"):
            utt["description"] = v["acting"]
        if v.get("speed"):
            utt["speed"] = v["speed"]
        body = {"utterances": [utt], "format": {"type": "wav"}}
        if v.get("version"):  # pin the Octave model; unset, Hume routes each request itself (the 30 Oct baseline did)
            body["version"] = str(v["version"])
        # the picked candidate's audition sets the delivery for every line (else the film's first read does)
        first = v.get("context_generation") or context.get(fid) or next((x["generation_id"] for x in log.values()), None)
        if first:  # the film's first read sets the delivery the rest follow
            body["context"] = {"generation_id": first}
        g = post(API, body)["generations"][0]
        (d / f"{k}.wav").write_bytes(wav_of(g))
        context.setdefault(fid, g["generation_id"])
        log[k] = {"text": say, "generation_id": g["generation_id"], "duration": g["duration"], "characters": len(say)}
        log_path.write_text(json.dumps(log, indent=1, ensure_ascii=False) + "\n")
        print(f"{fid} {k} {g['duration']:.2f} s  {say}")


EL_API = "https://api.elevenlabs.io/v1/text-to-speech"
EL_FORMAT = "mp3_44100_192"  # the best the Creator plan allows (44.1 kHz PCM needs Pro); decoded to wav for the edit


def el_post(voice_id, body):
    """(mp3 bytes, request id, characters billed). Stops on any error rather than retrying: a retry could bill twice."""
    key = os.environ.get("ELEVENLABS_API_KEY")
    if not key:
        sys.exit("ELEVENLABS_API_KEY is not set: run under op run with the studio's tools/elevenlabs.env.op")
    req = urllib.request.Request(f"{EL_API}/{voice_id}?output_format={EL_FORMAT}", data=json.dumps(body).encode(),
                                 method="POST", headers={"xi-api-key": key, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            return r.read(), r.headers.get("request-id"), r.headers.get("character-cost")
    except urllib.error.HTTPError as e:
        sys.exit(f"ElevenLabs {e.code}: {e.read().decode(errors='replace')[:500]}")


def to_wav(mp3, wav, filt):
    """The read as ElevenLabs sent it stays in the MP3; the WAV the edit mixes carries the voice's treatment, if any."""
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(mp3)] + (["-af", filt] if filt else []) + [str(wav)], check=True)


def el_lines(cfg, ids):
    """Each film's lines in order, each stitched to the up-to-3 reads before it (previous_request_ids) so the delivery
    carries across lines; a re-read line is also stitched to the reads after it."""
    v = cfg["voice"]
    tr = v.get("treatment") or {}
    treat_name, treat_filter = (tr.get("name"), tr.get("filter", "")) if tr.get("on") else (None, "")
    facts = F.build()
    films = {fid: narration(cfg, fid, facts) for fid in ids}
    todo = [(fid, k, say) for fid in ids for k, say in films[fid] if not (VO / fid / f"{k}.wav").exists()]
    gate(sum(len(s) for *_, s in todo), f"lines: {len(todo)} to read with ElevenLabs {v['model_id']}")
    for fid in ids:
        d = VO / fid
        d.mkdir(parents=True, exist_ok=True)
        log_path = d / "lines.json"
        log = json.loads(log_path.read_text()) if log_path.exists() else {}
        order = [k for k, _ in films[fid]]
        for i, (k, say) in enumerate(films[fid]):
            if (d / f"{k}.wav").exists():
                if log.get(k, {}).get("treatment") != treat_name and (d / f"{k}.mp3").exists():
                    to_wav(d / f"{k}.mp3", d / f"{k}.wav", treat_filter)
                    log[k]["treatment"] = treat_name
                    log_path.write_text(json.dumps(log, indent=1, ensure_ascii=False) + "\n")
                    print(f"{fid} {k} re-made with {treat_name}")
                continue
            rid = lambda ks: [log[x]["request_id"] for x in ks if log.get(x, {}).get("request_id")]
            body = {"text": say, "model_id": v["model_id"], "voice_settings": v.get("settings") or None,
                    "previous_request_ids": rid(order[max(0, i - 3):i])[-3:]}
            nxt = rid(order[i + 1:i + 4])
            if nxt:
                body["next_request_ids"] = nxt
            if v.get("seed") is not None:
                body["seed"] = v["seed"]
            mp3, request_id, cost = el_post(v["id"], body)
            (d / f"{k}.mp3").write_bytes(mp3)
            to_wav(d / f"{k}.mp3", d / f"{k}.wav", treat_filter)
            dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                        str(d / f"{k}.wav")], capture_output=True, text=True, check=True).stdout)
            log[k] = {"text": say, "provider": "elevenlabs", "request_id": request_id, "duration": round(dur, 3),
                      "characters": len(say), "billed": int(cost) if cost and cost.isdigit() else cost, "treatment": treat_name}
            log_path.write_text(json.dumps(log, indent=1, ensure_ascii=False) + "\n")
            print(f"{fid} {k} {dur:.2f} s  billed {cost}  {say}")


def main():
    cfg = json.loads((HERE / "films.json").read_text())
    if cfg["voice"].get("provider") == "elevenlabs":
        if len(sys.argv) > 1 and sys.argv[1] == "lines":
            el_lines(cfg, [a for a in sys.argv[2:] if a in cfg["films"]] or list(cfg["films"]))
            return
        sys.exit("with an ElevenLabs voice only `lines` runs here; design and save voices with the pinned ElevenLabs CLI")
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "design":
        design(cfg)
    elif cmd == "save" and len(sys.argv) > 2:
        save(cfg, sys.argv[2])
    elif cmd == "lines":
        lines(cfg, [a for a in sys.argv[2:] if a in cfg["films"]] or list(cfg["films"]))
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
