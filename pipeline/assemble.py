"""Combine rendered frames, voice track, optional music and burned-in captions into the final Short.

Usage: python assemble.py build/ep01 [music.mp3]
Reads build/ep01/{frames/,voice.wav,timing.json}; writes build/ep01/final.mp4 (1080x1920, H.264).
"""
import json
import os
import subprocess
import sys

GAP = 0.25  # must match tts.GAP
WORDS_PER_CAPTION = 3
CHARACTER_COLOUR = "&H0035D7FF"  # ASS is BGR: warm yellow for characters, white for the narrator


def ts(t):
    h, rem = divmod(max(t, 0), 3600)
    m, s = divmod(rem, 60)
    return f"{int(h)}:{int(m):02d}:{s:05.2f}"


def captions(timing):
    head = """[Script Info]
ScriptType: v4.00+
PlayResX: 720
PlayResY: 1280
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,DejaVu Sans,62,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,5,2,2,40,40,430,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    out = [head]
    for shot in timing["shots"]:
        words = shot["text"].split()
        groups = [words[i:i + WORDS_PER_CAPTION] for i in range(0, len(words), WORDS_PER_CAPTION)]
        speech = max(0.3, shot["end"] - shot["start"] - GAP)
        total_chars = sum(len(" ".join(g)) + 2 for g in groups)
        t = shot["start"]
        colour = "" if shot["speaker"] == "Narrator" else "{\\c" + CHARACTER_COLOUR + "}"
        for g in groups:
            d = speech * (len(" ".join(g)) + 2) / total_chars
            text = " ".join(g).upper()
            # small pop-in animation for each caption
            anim = "{\\fscx80\\fscy80\\t(0,80,\\fscx100\\fscy100)}"
            out.append(f"Dialogue: 0,{ts(t)},{ts(t + d)},Cap,,0,0,0,,{anim}{colour}{text}\n")
            t += d
    return "".join(out)


def main():
    build = sys.argv[1]
    music = sys.argv[2] if len(sys.argv) > 2 else None
    timing = json.load(open(os.path.join(build, "timing.json")))
    ass = os.path.join(build, "captions.ass")
    open(ass, "w").write(captions(timing))
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
           "-framerate", str(timing["fps"]), "-i", os.path.join(build, "frames", "%04d.jpg"),
           "-i", os.path.join(build, "voice.wav")]
    if music:
        cmd += ["-stream_loop", "-1", "-i", music,
                "-filter_complex", "[2:a]volume=0.12[m];[1:a][m]amix=inputs=2:duration=first:normalize=0[a]",
                "-map", "0:v", "-map", "[a]"]
    else:
        cmd += ["-map", "0:v", "-map", "1:a"]
    cmd += ["-vf", f"scale=1080:1920:flags=lanczos,subtitles={ass}",
            "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart",
            os.path.join(build, "final.mp4")]
    subprocess.run(cmd, check=True)
    print("wrote", os.path.join(build, "final.mp4"))


if __name__ == "__main__":
    main()
