from pathlib import Path
import zipfile

zip_path = Path(r"C:\datasets\ts-satfire\ts-satfire.zip")
extract_dir = Path(r"C:\datasets\ts-satfire")

print("Zip exists:", zip_path.exists())
print("Zip size GB:", zip_path.stat().st_size / 1024**3)

with zipfile.ZipFile(zip_path, "r") as z:
    members = z.infolist()
    print("Number of files inside zip:", len(members))

    total_size = sum(m.file_size for m in members)
    print("Uncompressed size GB:", total_size / 1024**3)

    for i, member in enumerate(members, start=1):
        z.extract(member, extract_dir)

        if i % 100 == 0 or i == len(members):
            print(f"Extracted {i}/{len(members)} files")

print("Extraction complete.")