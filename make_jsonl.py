import os
import re
import json
from pathlib import Path

# =========================================================
# CONFIG
# =========================================================

INPUT_FOLDER = "structured_dataset"
OUTPUT_FOLDER = "split_structured_json"

MAX_ANALYST_WORDS = 350

Path(OUTPUT_FOLDER).mkdir(exist_ok=True)

# =========================================================
# CLEAN TEXT
# =========================================================

def clean_text(text):

    # remove subtitle noise
    noise_patterns = [
        r"\[মিউজিক\]",
        r"\[গলা পরিষ্কার করা\]",
        r"\[হাসি\]",
        r"\[তালি\]",
        r"&gt;&gt;",
        r"\s+"
    ]

    for pattern in noise_patterns:
        text = re.sub(pattern, " ", text)

    return text.strip()


# =========================================================
# SPLIT LONG TEXT
# =========================================================

def split_long_text(text, max_words=350):

    words = text.split()

    chunks = []

    for i in range(0, len(words), max_words):

        chunk = " ".join(words[i:i + max_words])

        chunks.append(chunk)

    return chunks


# =========================================================
# PROCESS SINGLE FILE
# =========================================================

def process_file(filepath):

    with open(filepath, "r", encoding="utf-8") as f:
        data = json.load(f)

    new_turns = []

    for turn in data["turns"]:

        speaker = turn["speaker"]

        text = clean_text(turn["text"])

        # ---------------------------------------------
        # Split only Political_Analyst long responses
        # ---------------------------------------------
        if speaker == "Political_Analyst":

            chunks = split_long_text(
                text,
                max_words=MAX_ANALYST_WORDS
            )

            for chunk in chunks:

                new_turns.append({
                    "speaker": "Political_Analyst",
                    "text": chunk
                })

        else:

            new_turns.append({
                "speaker": speaker,
                "text": text
            })

    final_data = {
        "index": data.get("index"),
        "video_id": data.get("video_id"),
        "source_url": data.get("source_url"),
        "turns": new_turns
    }

    return final_data


# =========================================================
# MAIN LOOP
# =========================================================

files = sorted(
    Path(INPUT_FOLDER).glob("*.json"),
    key=lambda x: int(x.stem)
)

for file in files:

    try:

        processed_data = process_file(file)

        output_path = Path(OUTPUT_FOLDER) / file.name

        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(
                processed_data,
                f,
                ensure_ascii=False,
                indent=2
            )

        print(f"Processed: {file.name}")

    except Exception as e:

        print(f"Error processing {file.name}: {e}")

print("\nDONE")