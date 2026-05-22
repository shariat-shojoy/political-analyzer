import json
from pathlib import Path

# =========================================================
# CONFIG
# =========================================================

INPUT_FOLDER = "split_structured_json"
OUTPUT_FILE = "train_dataset.jsonl"

# =========================================================
# BUILD TRAINING SAMPLES
# =========================================================

training_samples = []

files = sorted(
    Path(INPUT_FOLDER).glob("*.json"),
    key=lambda x: int(x.stem)
)

for file in files:

    try:

        with open(file, "r", encoding="utf-8") as f:
            data = json.load(f)

        turns = data.get("turns", [])

        # -------------------------------------------------
        # Convert Host -> user
        # Convert Political_Analyst -> assistant
        # -------------------------------------------------

        i = 0

        while i < len(turns) - 1:

            current_turn = turns[i]
            next_turn = turns[i + 1]

            # ---------------------------------------------
            # Host -> Political_Analyst pair
            # ---------------------------------------------

            if (
                current_turn["speaker"] == "Host"
                and next_turn["speaker"] == "Political_Analyst"
            ):

                sample = {
                    "messages": [
                        {
                            "role": "user",
                            "content": current_turn["text"].strip()
                        },
                        {
                            "role": "assistant",
                            "content": next_turn["text"].strip()
                        }
                    ]
                }

                training_samples.append(sample)

            i += 1

    except Exception as e:

        print(f"Error processing {file.name}: {e}")

# =========================================================
# SAVE JSONL
# =========================================================

with open(OUTPUT_FILE, "w", encoding="utf-8") as f:

    for sample in training_samples:

        f.write(
            json.dumps(
                sample,
                ensure_ascii=False
            ) + "\n"
        )

# =========================================================
# DONE
# =========================================================

print(f"\nDONE")
print(f"Total samples: {len(training_samples)}")
print(f"Saved to: {OUTPUT_FILE}")