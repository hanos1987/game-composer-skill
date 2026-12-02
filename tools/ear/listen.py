#!/usr/bin/env python3
# The ear check: one command that listens to a render and says in plain words what it sounds like and whether it
# needs a revision before the director hears it.
#
# What it does: runs the three ears on one audio file and prints a short verdict.
#   1. style.py (LAION CLAP): ranks the style bank plus the --style target, and the era index (matched
#      modern-vs-dated prompt pairs), judged against thresholds only when --calibration gives a file of them.
#   2. tagger.py (AST AudioSet): genre, instrument, mood and role tags with confidences.
#   3. critic.py (Qwen3-Omni-30B-A3B on the CPU): listens to the loudest 30 s and answers in words (description,
#      genre, instruments, production era, sound source, mix problems, dated yes/no, style match).
# The critic's server starts first and loads while CLAP and AST run. Without a calibration file style prompts are
# ranked by raw CLAP similarity; with one that holds reference embeddings (catalog_embs) they are ranked as z-scores
# against those renders, so "closest style" means "more like this than the usual cue".
# Calibration is optional (--calibration FILE or EAR_CALIBRATION; see README.md for the format). Without it the two
# calibrated flags below are off and everything else works the same. Flags, each naming the ear that raised it:
#   READS AS DATED / READS AS DATED MIDI  a calibrated number on the dated side of the line (REVISE only when
#                                         that number split liked from dated strongly, gap >= 25 % of range)
#   SOUNDS LIKE GM/SOUNDFONT              the critic hears General MIDI / soundfont sound or calls it dated
#   READS AS 16-BIT                       the critic or CLAP hears chiptune (ignored when the target is retro)
#   OFF-STYLE                             the target ranks below 3rd and > 1 z behind, or the critic says no
#   DRUMS BURIED                          the critic's mix notes (AST can't judge drum level; see solo.py shares)
#   MIX (note)                            any other mix problem the critic names
# Verdict: REVISE on any flag that is not a note; otherwise PASS. Read README.md ("What the ears can and can't
# hear"): PASS means "no ear objects", not proof that the cue sounds modern.
#
# How to run: python3 tools/ear/listen.py <audio> [--style "<target sentence>"] [--no-critic] [--clips N]
#             [--calibration FILE] [--json out.json]   (about 1.5 min on the CPU; re-runs itself under the ear venv)

import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ensure_venv, fmt_time  # noqa: E402

RETRO_WORDS = re.compile(r"16-?bit|snes|chiptune|8-?bit|retro|nes\b|genesis|mega drive", re.I)
MIDI_WORDS = re.compile(r"general midi|\bmidi\b|soundfont|sound card|chiptune|8-bit|16-bit|synthesi[sz]ed orchestra", re.I)
BURIED = re.compile(r"(drum|percussion|kick|snare)[^.;]{0,40}(buried|quiet|weak|low in the mix|lack|thin|lost|"
                    r"missing|recessed|too soft|underpowered|not punchy)|(buried|weak|quiet|thin|lack\w*)[^.;]{0,30}"
                    r"(drum|percussion|kick|snare)", re.I)


def load_cal(path=None):
    """Thresholds and reference embeddings from an optional calibration file (path, else EAR_CALIBRATION), or {}
    when there is none. A file that is named but cannot be read stops with a message."""
    path = path or os.environ.get("EAR_CALIBRATION")
    if not path:
        return {}
    try:
        with open(path) as f:
            cal = json.load(f)
    except (OSError, ValueError) as e:
        raise SystemExit(f"ear: cannot read the calibration file {path}: {e}")
    return cal if isinstance(cal, dict) else {}


FEATURE_TEXT = {  # calibrated feature -> (flag, plain reason)
    "era_index": ("READS AS DATED MIDI", "CLAP era index"),
    "ast_vgm": ("READS AS DATED MIDI", "AST 'Video game music'"),
    "ast_theme": ("READS AS DATED", "AST 'Theme music' (a classic theme-tune/fanfare character)"),
    "ast_soundtrack": ("READS AS DATED", "AST 'Soundtrack music'"),
}


def judge(style_res, tag_res, crit_res, target, cal, tagger, zranked):
    """Flags (list of (name, why, strong)) and the summary numbers listen prints. strong=True flags make the
    verdict REVISE; weak ones are notes."""
    flags = []
    sep = cal.get("separation", {})
    strong_share = cal.get("strong_gap_share", 0.25)
    retro_target = bool(target and RETRO_WORDS.search(target))
    vals = {"era_index": style_res["overall"]["era_index"],
            "ast_vgm": tagger.conf(tag_res, "Video game music"),
            "ast_theme": tagger.conf(tag_res, "Theme music"),
            "ast_soundtrack": tagger.conf(tag_res, "Soundtrack music")}

    # calibrated numbers: flag when on the dated side of the line; REVISE only on a strong split
    for k, v in vals.items():
        cs = sep.get(k, {})
        if not cs.get("separates") or (retro_target and k in ("ast_vgm", "era_index")):
            continue
        dated_side = v < cs["threshold"] if cs["direction"] > 0 else v > cs["threshold"]
        if dated_side:
            name, what = FEATURE_TEXT[k]
            strong = cs["gap_share"] >= strong_share
            flags.append((name, f"{what} {v:.2f} is past the calibrated line {cs['threshold']:.2f} "
                          f"(liked {min(cs['liked']):.2f}-{max(cs['liked']):.2f}, dated "
                          f"{min(cs['dated']):.2f}-{max(cs['dated']):.2f})" + ("" if strong else "; weak split, note only"),
                          strong))

    # the critic's words: General MIDI / soundfont / chiptune sound, dated
    clips = (crit_res or {}).get("clips", [])
    for c in clips:
        f = c["fields"]
        src = f.get("sound_source", "")
        at = f"critic at {fmt_time(c['start_s'])}"
        if re.search(r"chiptune|8-?bit|16-?bit", src, re.I):
            if not retro_target:
                flags.append(("READS AS 16-BIT", f"{at}: {src[:100]}", True))
        elif MIDI_WORDS.search(src) or f.get("dated", "").lower().startswith("yes"):
            flags.append(("SOUNDS LIKE GM/SOUNDFONT", f"{at}: dated {f.get('dated', '?')[:80]}; era "
                          f"{f.get('production_era', '?')[:60]}; source {src[:70]}", not retro_target))
    # CLAP against the reference renders: mean z of the modern and of the dated prompts. It splits the extremes
    # (modern hybrid renders against 16-bit ones) but not finer verdicts, so only the retro case is strong.
    zmod = zdat = zret = None
    if zranked:
        zmod = sum(r["z"] for r in zranked if r["group"] == "modern") / max(1, sum(r["group"] == "modern" for r in zranked))
        zdat = sum(r["z"] for r in zranked if r["group"] == "dated") / max(1, sum(r["group"] == "dated" for r in zranked))
        zret = max([r["z"] for r in zranked if r["group"] == "retro"] or [0.0])
        if zret >= 1.0 and zmod <= -1.0 and not retro_target:
            flags.append(("READS AS 16-BIT", f"CLAP: retro prompt z {zret:+.1f}, modern prompts z {zmod:+.1f} against the "
                          "reference renders", True))
        elif zmod - zdat < -1.0 and not retro_target:
            flags.append(("READS AS DATED MIDI", f"CLAP leans to the old/MIDI prompts (modern z {zmod:+.1f}, dated z "
                          f"{zdat:+.1f}); not calibrated against verdicts, note only", False))

    # off-style: where the target ranks against the catalog-relative bank
    tgt = None
    if target:
        rows = zranked or [dict(r, z=r["sim"]) for r in style_res["overall"]["ranked"]]
        rank = next(i for i, r in enumerate(rows, 1) if r["prompt"] == target)
        t, best = rows[rank - 1], rows[0]
        tgt = {"rank": rank, "of": len(rows), "sim": t["sim"], "z": t.get("z")}
        if zranked and rank > 3 and best["z"] - t["z"] > 1.0:
            flags.append(("OFF-STYLE", f"CLAP ranks the target {rank}/{len(rows)} against the references (z {t['z']:+.1f}); "
                          f"it leans to '{best['prompt']}' (z {best['z']:+.1f})", True))
        for c in clips:
            m = c["fields"].get("style_match", "")
            if m.lower().startswith("no"):
                flags.append(("OFF-STYLE", f"critic at {fmt_time(c['start_s'])}: {m[:110]}", True))

    # drums buried: the critic's mix notes only (AST hears drums at ~0.00 even in a full-kit metal mix, so it
    # can't judge drum level); cross-check with solo.py's energy shares
    for c in clips:
        mp = c["fields"].get("mix_problems", "")
        if BURIED.search(mp):
            flags.append(("DRUMS BURIED", f"critic at {fmt_time(c['start_s'])}: {mp[:120]}", True))
        elif mp and not re.match(r"\W*none", mp, re.I):
            flags.append(("MIX", f"critic at {fmt_time(c['start_s'])}: {mp[:140]}", False))
    return flags, dict(vals, target=tgt, z_modern=zmod, z_dated=zdat, z_retro=zret)


def main():
    ap = argparse.ArgumentParser(description="Ear check: what a render sounds like and whether to revise it.")
    ap.add_argument("audio")
    ap.add_argument("--style", help='target style sentence, e.g. "modern 2026 film score hybrid"')
    ap.add_argument("--no-critic", action="store_true", help="skip the Qwen3-Omni critic (CLAP + AST only, ~30 s)")
    ap.add_argument("--clips", type=int, default=1, help="critic excerpts (1-3, default 1: the loudest 30 s)")
    ap.add_argument("--calibration", help="optional calibration JSON (thresholds and reference embeddings; see "
                                          "README.md); default EAR_CALIBRATION, else none")
    ap.add_argument("--json", help="write every ear's full result here")
    a = ap.parse_args()

    from style import StyleScorer
    from tagger import Tagger
    srv = None
    if not a.no_critic:
        from critic import Server
        srv = Server()  # starts loading now; CLAP and AST run meanwhile
    try:
        scorer = StyleScorer()
        style_res = scorer.score(a.audio, [a.style] if a.style else None)
        tagger = Tagger()
        tag_res = tagger.tag(a.audio)
        crit_res = None
        if srv is not None:
            from critic import critique
            srv.__enter__()
            crit_res = critique(a.audio, a.style, a.clips, srv=srv)
    finally:
        if srv is not None:
            srv.__exit__(None, None, None)

    cal = load_cal(a.calibration)
    zranked = scorer.zscores(style_res, cal["catalog_embs"]) if cal.get("catalog_embs") else None
    flags, nums = judge(style_res, tag_res, crit_res, a.style, cal, tagger, zranked)
    o = style_res["overall"]
    g = tag_res["groups"]
    print(f"EAR CHECK  {os.path.basename(a.audio)}  {fmt_time(style_res['duration_s'])}")
    if crit_res:
        f = crit_res["clips"][0]["fields"]
        print(f"Sounds like: {f.get('description', '(no description)')}")
        print(f"  critic: genre {f.get('genre', '?')}; era {f.get('production_era', '?')}; "
              f"source {f.get('sound_source', '?')}")
        print(f"  instruments heard: {f.get('instruments', '?')}")
    if zranked:
        print("Closest style (CLAP, against the reference renders): " + "; ".join(
            f"'{r['prompt']}' z {r['z']:+.1f}" for r in zranked[:3]))
    else:
        print(f"Closest style (CLAP raw): '{o['ranked'][0]['prompt']}' {o['ranked'][0]['sim']:.3f}")
    if nums["target"]:
        t = nums["target"]
        print(f"Target '{a.style}': rank {t['rank']}/{t['of']} (sim {t['sim']:.3f}"
              + (f", z {t['z']:+.1f})" if t.get("z") is not None else ")"))
    es = cal.get("separation", {}).get("era_index", {})
    line = f"Era (CLAP): pair index {nums['era_index']:+.3f}"
    if nums.get("z_modern") is not None:
        line += f", catalog z modern {nums['z_modern']:+.1f} / dated {nums['z_dated']:+.1f}"
    if es.get("separates"):
        line += f"  (calibrated line {es['threshold']:+.3f})"
    elif es:
        line += "  (did not separate the liked from the dated renders; reference only)"
    else:
        line += "  (no calibration file: reference only)"
    print(line)
    print("Tags (AST): genre " + ", ".join(f"{x['tag']} {x['conf']:.2f}" for x in g["genre"][:3])
          + " | instruments " + ", ".join(f"{x['tag']} {x['conf']:.2f}" for x in g["instrument"][:4]))
    print("            mood " + ", ".join(f"{x['tag']} {x['conf']:.2f}" for x in g["mood"][:3])
          + " | role " + ", ".join(f"{x['tag']} {x['conf']:.2f}" for x in g["role"][:3]))
    print("Flags:" + ("" if flags else " none"))
    for name, why, strong in flags:
        print(f"  - {name}{'' if strong else ' (note)'}: {why}")
    revise = [n for n, _, strong in flags if strong]
    if revise:
        print(f"Verdict: REVISE before it goes to the director ({', '.join(sorted(set(revise)))})")
    else:
        print("Verdict: PASS (no ear objects; still listen to the flagged mix notes)")
    if a.json:
        with open(a.json, "w") as fh:
            json.dump({"style": style_res, "tags": tag_res, "critic": crit_res, "flags": flags, "numbers": nums}, fh,
                      indent=1)


if __name__ == "__main__":
    ensure_venv()
    main()
