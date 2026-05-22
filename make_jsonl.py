import os
import re
import json
from pathlib import Path

# =========================================================
# CONFIG
# =========================================================

INPUT_DIR = "playlist_subtitles"
OUTPUT_DIR = "structured_dataset"

Path(OUTPUT_DIR).mkdir(exist_ok=True)

# =========================================================
# CLEAN TEXT
# =========================================================

def clean_text(text):

    patterns = [
        r"\[মিউজিক\]",
        r"\[গলা পরিষ্কার করা\]",
        r"&gt;&gt;",
        r">>",
        r"\[.*?\]"
    ]

    for p in patterns:
        text = re.sub(p, " ", text)

    text = re.sub(r"\s+", " ", text)

    return text.strip()

# =========================================================
# SPLIT QUESTION / ANSWER
# =========================================================

def split_dialogue(text):

    # Split using >>
    parts = re.split(r"&gt;&gt;|>>", text)

    cleaned_parts = []

    for p in parts:

        p = clean_text(p)

        if len(p) > 20:
            cleaned_parts.append(p)

    # Fallback
    if len(cleaned_parts) < 2:

        return [
            {
                "speaker": "Political_Analyst",
                "text": clean_text(text)
            }
        ]

    # First chunk = host
    host_text = cleaned_parts[0]

    # Remaining = analyst
    analyst_text = " ".join(cleaned_parts[1:])

    turns = [
        {
            "speaker": "Host",
            "text": host_text
        },
        {
            "speaker": "Political_Analyst",
            "text": analyst_text
        }
    ]

    return turns

# =========================================================
# PROCESS FILE
# =========================================================

def process_file(filepath):

    with open(filepath, "r", encoding="utf-8") as f:
        data = json.load(f)

    raw_text = data.get("text", "")

    turns = split_dialogue(raw_text)

    structured = {
        "index": data.get("index"),
        "video_id": data.get("video_id"),
        "source_url": data.get("source_url"),
        "turns": turns
    }

    output_path = os.path.join(
        OUTPUT_DIR,
        filepath.name
    )

    with open(output_path, "w", encoding="utf-8") as f:

        json.dump(
            structured,
            f,
            ensure_ascii=False,
            indent=2
        )

    print(f"Processed: {filepath.name}")

# =========================================================
# MAIN
# =========================================================

files = sorted(Path(INPUT_DIR).glob("*.json"))

for file in files:

    process_file(file)

print("\nALL FILES COMPLETED")