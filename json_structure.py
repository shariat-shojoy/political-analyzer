import os
import re
import json
from pathlib import Path

# =========================================================
# CONFIG
# =========================================================

INPUT_DIR = "playlist_subtitles"
OUTPUT_DIR = "processed_json"

Path(OUTPUT_DIR).mkdir(exist_ok=True)

SYSTEM_PROMPTS = [
    "You are a Bangladeshi political talk show analyst.",
    "You are a Bangladeshi TV political debate speaker.",
    "You are a political commentator discussing Bangladeshi current affairs.",
]

# =========================================================
# CLEANING FUNCTIONS
# =========================================================

def clean_text(text):

    # Remove html artifacts
    text = text.replace("&gt;&gt;", " ")
    text = text.replace(">>", " ")

    # Remove extra spaces
    text = re.sub(r"\s+", " ", text)

    # Remove repeated punctuation
    text = re.sub(r"([।!?]){2,}", r"\1", text)

    # Remove repeated words (simple heuristic)
    text = re.sub(r"\b(\w+)( \1\b)+", r"\1", text)

    return text.strip()


def split_sentences(text):

    # Bangla sentence split
    sentences = re.split(r'(?<=[।!?])\s+', text)

    cleaned = []

    for s in sentences:
        s = s.strip()

        # Remove tiny noisy chunks
        if len(s) < 20:
            continue

        cleaned.append(s)

    return cleaned


# =========================================================
# CREATE TRAINING SAMPLES
# =========================================================

QUESTION_PATTERNS = [
    "কেন",
    "কি",
    "কিভাবে",
    "উচিত",
    "প্রশ্ন",
    "দায়ী",
    "ব্যর্থ",
    "যৌক্তিক",
]


def is_question(sentence):

    for q in QUESTION_PATTERNS:
        if q in sentence:
            return True

    if sentence.endswith("?"):
        return True

    return False


def build_samples(sentences, video_id):

    samples = []

    i = 0

    while i < len(sentences) - 2:

        current = sentences[i]

        # Detect possible question
        if is_question(current):

            response = []

            # Collect next few sentences as assistant response
            for j in range(i + 1, min(i + 5, len(sentences))):

                if is_question(sentences[j]):
                    break

                response.append(sentences[j])

            if len(response) > 0:

                sample = {
                    "messages": [
                        {
                            "role": "system",
                            "content": SYSTEM_PROMPTS[i % len(SYSTEM_PROMPTS)]
                        },
                        {
                            "role": "user",
                            "content": current
                        },
                        {
                            "role": "assistant",
                            "content": " ".join(response)
                        }
                    ],
                    "metadata": {
                        "video_id": video_id,
                        "language": "bn",
                        "topic": "politics",
                        "style": "talkshow"
                    }
                }

                samples.append(sample)

        i += 1

    return samples


# =========================================================
# PROCESS SINGLE FILE
# =========================================================

def process_file(filepath):

    with open(filepath, "r", encoding="utf-8") as f:
        data = json.load(f)

    text = data.get("text", "")
    video_id = data.get("video_id", "unknown")

    cleaned_text = clean_text(text)

    sentences = split_sentences(cleaned_text)

    samples = build_samples(sentences, video_id)

    output = {
        "video_id": video_id,
        "source_url": data.get("source_url", ""),
        "language": "bn",
        "topic": "politics",
        "samples": samples
    }

    original_filename = Path(filepath).name

    output_path = os.path.join(
    OUTPUT_DIR,
    original_filename
    )

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print(f"Processed: {filepath}")
    print(f"Generated Samples: {len(samples)}")


# =========================================================
# MAIN LOOP
# =========================================================

all_files = list(Path(INPUT_DIR).glob("*.json"))

for file in all_files:
    process_file(file)

print("\nDONE PROCESSING ALL FILES")