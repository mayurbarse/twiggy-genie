
import zipfile
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
ZIP_PATH = BASE_DIR / "data" / "1797832421911-twiggy_genie_v1.zip"
OUTPUT_DIR = BASE_DIR / "app" / "seed"

if not ZIP_PATH.exists():
    raise FileNotFoundError(f"Dataset ZIP not found: {ZIP_PATH}")

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

required_files = [
    "restaurants.json",
    "dishes.json",
    "intents.json",
    "README.md",
]

with zipfile.ZipFile(ZIP_PATH, "r") as archive:
    available_files = archive.namelist()

    for filename in required_files:
        matches = [
            name for name in available_files
            if name.endswith("/" + filename)
        ]

        if not matches:
            raise FileNotFoundError(
                f"Missing dataset file: {filename}"
            )

        content = archive.read(matches[0])
        (OUTPUT_DIR / filename).write_bytes(content)

print("\nDataset extraction completed!")

for filename in required_files:
    file_path = OUTPUT_DIR / filename
    print(f"{filename}: {file_path.stat().st_size:,} bytes")

print("\nAll files extracted successfully.")
