import os
import re
import json
import requests
from pathlib import Path
from tqdm import tqdm

# =========================================================
# CONFIG
# =========================================================

INPUT_DIR = "playlist_subtitles"
OUTPUT_DIR = "structured_dataset"

LLAMA_CPP_URL = "http://localhost:8080/completion"

MODEL_TEMPERATURE = 0.2
MAX_TOKENS = 2048

Path(OUTPUT_DIR).mkdir(exist_ok=True)

# =========================================================
# CLEAN RAW TEXT BEFORE LLM
# =========================================================

def basic_clean(text):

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
# CHUNKING
# =========================================================

def chunk_text(text, chunk_size=3500):

    words = text.split()

    chunks = []

    current = []

    current_len = 0

    for word in words:

        current.append(word)
        current_len += len(word)

        if current_len >= chunk_size:

            chunks.append(" ".join(current))
            current = []
            current_len = 0

    if current:
        chunks.append(" ".join(current))

    return chunks

# =========================================================
# PROMPT
# =========================================================

SYSTEM_PROMPT = """
You are an expert dataset formatter for Bangladeshi political TV talk shows.

Your tasks:

1. Remove subtitle noise:
- [মিউজিক]
- [গলা পরিষ্কার করা]
- HTML artifacts
- repeated symbols

2. Reconstruct natural conversation.

3. Detect conversational turns.

4. Assign speakers:
- Host
- Political_Analyst

5. Preserve natural Bangla political conversational style.

6. Keep emotional and rhetorical structure intact.

7. Split extremely long monologues into smaller conversational parts.

8. Output ONLY valid JSON.

Output format:

{
  "turns": [
    {
      "speaker": "Host",
      "text": "..."
    },
    {
      "speaker": "Political_Analyst",
      "text": "..."
    }
  ]
}
"""

# =========================================================
# LLM CALL
# =========================================================

def call_llm(text_chunk):

    prompt = f"""
{SYSTEM_PROMPT}

Subtitle Text:
{text_chunk}

JSON Output:
"""

    payload = {
        "prompt": prompt,
        "n_predict": MAX_TOKENS,
        "temperature": MODEL_TEMPERATURE,
        "top_p": 0.9,
        "stop": ["</s>"]
    }

    response = requests.post(
        LLAMA_CPP_URL,
        json=payload
    )

    result = response.json()

    return result["content"]

# =========================================================
# SAFE JSON PARSER
# =========================================================

def safe_parse_json(text):

    try:
        start = text.find("{")
        end = text.rfind("}") + 1

        cleaned = text[start:end]

        return json.loads(cleaned)

    except Exception as e:

        print("JSON PARSE FAILED")
        print(e)

        return None

# =========================================================
# PROCESS FILE
# =========================================================

def process_file(filepath):

    with open(filepath, "r", encoding="utf-8") as f:
        raw_data = json.load(f)

    raw_text = raw_data["text"]

    cleaned_text = basic_clean(raw_text)

    chunks = chunk_text(cleaned_text)

    all_turns = []

    for chunk in tqdm(chunks, desc=f"{filepath.name}"):

        llm_output = call_llm(chunk)

        parsed = safe_parse_json(llm_output)

        if parsed and "turns" in parsed:

            all_turns.extend(parsed["turns"])

    final_output = {
        "index": raw_data.get("index"),
        "video_id": raw_data.get("video_id"),
        "source_url": raw_data.get("source_url"),
        "turns": all_turns
    }

    output_path = os.path.join(
        OUTPUT_DIR,
        filepath.name
    )

    with open(output_path, "w", encoding="utf-8") as f:

        json.dump(
            final_output,
            f,
            ensure_ascii=False,
            indent=2
        )

# =========================================================
# MAIN
# =========================================================

files = sorted(Path(INPUT_DIR).glob("*.json"))

for file in files:

    print(f"\nPROCESSING: {file.name}")

    process_file(file)

print("\nALL FILES COMPLETED")