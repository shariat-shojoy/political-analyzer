import os
import re
import json
import subprocess
from pathlib import Path
import webvtt


# ==========================================
# CONFIG
# ==========================================

OUTPUT_DIR = "subtitle_json_storage"

Path(OUTPUT_DIR).mkdir(exist_ok=True)
#======================================
#overlap remover
#=======================================
def clean_subtitle_chunks(chunks):

    cleaned_chunks = []

    previous = ""

    for chunk in chunks:

        # Basic cleanup
        chunk = chunk.replace("\n", " ").strip()

        chunk = re.sub(r"\s+", " ", chunk)

        if not chunk:
            continue

        # Skip exact duplicates
        if chunk == previous:
            continue

        # Skip if current chunk already exists inside previous chunk
        if chunk in previous:
            continue

        # Skip if previous chunk already fully exists inside current
        if previous and previous in chunk:

            # Replace last chunk with bigger chunk
            if cleaned_chunks:
                cleaned_chunks[-1] = chunk

            previous = chunk
            continue

        # Word-level overlap removal
        prev_words = previous.split()
        curr_words = chunk.split()

        overlap = 0

        max_overlap = min(len(prev_words), len(curr_words), 20)

        for i in range(max_overlap, 0, -1):

            if prev_words[-i:] == curr_words[:i]:
                overlap = i
                break

        merged = " ".join(curr_words[overlap:])

        if merged.strip():
            cleaned_chunks.append(merged)

        previous = chunk

    # Final merge
    final_text = " ".join(cleaned_chunks)

    # Remove repeated neighboring phrases
    final_text = remove_repeated_phrases(final_text)

    # Final cleanup
    final_text = re.sub(r"\s+", " ", final_text)

    return final_text.strip()



def remove_repeated_phrases(text):

    words = text.split()

    result = []

    i = 0

    while i < len(words):

        repeated = False

        # Check phrase lengths
        for size in range(10, 2, -1):

            if i + 2 * size > len(words):
                continue

            first = words[i:i+size]
            second = words[i+size:i+2*size]

            if first == second:

                result.extend(first)

                i += 2 * size

                repeated = True
                break

        if not repeated:
            result.append(words[i])
            i += 1

    return " ".join(result)


# ==========================================
# EXTRACT VIDEO ID
# ==========================================

def extract_video_id(url):

    patterns = [
        r"(?:v=|\/)([0-9A-Za-z_-]{11}).*",
        r"youtu\.be\/([0-9A-Za-z_-]{11})"
    ]

    for pattern in patterns:

        match = re.search(pattern, url)

        if match:
            return match.group(1)

    raise ValueError("Invalid YouTube URL")


# ==========================================
# DOWNLOAD SUBTITLE USING yt-dlp
# ==========================================

def download_subtitle(url, video_id):

    output_template = os.path.join(
        OUTPUT_DIR,
        f"{video_id}"
    )

    cmd = [
        "yt-dlp",

        "--write-sub",
        "--write-auto-sub",

        "--sub-langs", "bn,en",

        "--skip-download",

        "--sub-format", "vtt",

        "-o", output_template,

        url
    ]

    print("\nDownloading subtitle...\n")

    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True
    )

    print(result.stdout)

    if result.returncode != 0:
        print(result.stderr)

    return find_vtt_file(video_id)


# ==========================================
# FIND VTT FILE
# ==========================================

def find_vtt_file(video_id):

    for file in os.listdir(OUTPUT_DIR):

        if file.startswith(video_id) and file.endswith(".vtt"):

            return os.path.join(OUTPUT_DIR, file)

    return None


# ==========================================
# CONVERT VTT TO JSON
# ==========================================

def convert_vtt_to_json(vtt_path, video_id, source_url):

    chunks = []

    for caption in webvtt.read(vtt_path):

        text = caption.text.strip()

        if text:
            chunks.append(text)

    # CLEAN OVERLAPS
    full_text = clean_subtitle_chunks(chunks)

    final_json = {
        "video_id": video_id,
        "source_url": source_url,
        "text": full_text
    }

    json_path = os.path.join(
        OUTPUT_DIR,
        f"{video_id}.json"
    )

    with open(json_path, "w", encoding="utf-8") as f:

        json.dump(
            final_json,
            f,
            ensure_ascii=False,
            indent=4
        )

    print(f"\nSaved JSON:\n{json_path}")

    return json_path


# ==========================================
# MAIN PIPELINE
# ==========================================

def process_video(url):

    try:

        print(f"\nProcessing:\n{url}")

        video_id = extract_video_id(url)

        print(f"\nVideo ID: {video_id}")

        vtt_path = download_subtitle(url, video_id)

        if not vtt_path:

            print("\nNo subtitle found")
            return

        print(f"\nSubtitle File:\n{vtt_path}")

        json_path = convert_vtt_to_json(
            vtt_path,
            video_id,
            url
        )

        print(f"\nCompleted:\n{json_path}")

    except Exception as e:

        print(f"\nError: {e}")


# ==========================================
# RUN
# ==========================================

if __name__ == "__main__":

    url = input("Enter YouTube URL: ")

    process_video(url)