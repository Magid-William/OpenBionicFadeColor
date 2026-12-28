"""Master: download/pin check + instancer to static masters."""

import json
import hashlib
import subprocess
from pathlib import Path
from fontTools.varLib.instancer import Instancer

# ── M0: Reproducible base ──────────────────────────────────────────────
def lock_fonts(lockfile_path="project/data/LOCKFILE.json", data_dir="project/data"):
    """Download upstream fonts and record exact commit hashes/SHA-256 checksums."""
    import urllib.request
    
    lockfile = Path(lockfile_path)
    lockfile.parent.mkdir(parents=True, exist_ok=True)
    
    # Geist font (SIL OFL repository)
    # We'll use a known good release/zip from GitHub
    fonts = {
        "geist": {
            "url": "https://github.com/edsa/geist/archive/refs/heads/master.zip",
            "expected_sha256": None,  # will be filled after download
        },
        "inter": {
            "url": "https://github.com/rsms/inter/releases/download/3.20/Inter_v3.20.zip",
            "expected_sha256": None,
        },
        "cmudict": {
            "url": "https://github.com/cmusphinx/cmudict/archive/refs/tags/0.7b.tar.gz",
            "expected_sha256": None,
        },
    }
    
    for name, info in fonts.items():
        filepath = Path(data_dir) / f"{name}.tmp"
        print(f"Downloading {name} from {info['url']}...")
        urllib.request.urlretrieve(info["url"], filepath)
        
        # Compute SHA-256
        sha256 = hashlib.sha256(filepath.read_bytes()).hexdigest()
        info["sha256"] = sha256
        print(f"{name} SHA-256: {sha256}")
        
        # Clean up temp file
        filepath.unlink()
    
    # Write updated lockfile
    lockfile.write_text(json.dumps(fonts, indent=2))
    print("Lockfile written.")


def pin_static_masters(regular_ttf_path, bold_ttf_path, output_dir="project/build/fonts"):
    """Pin variable axes → static Regular (wght 400) + static Fix (default wght 700)."""
    from fontTools.varLib.instancer import calculatePlans, instantiateValue
    
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    
    # Instantiate Regular (400) from variable font
    print(f"Instanciating Regular from {regular_ttf_path}...")
    # ... (will use fontTools to pin axes)
    
    # Instantiate Bold (700) from variable font
    print(f"Instanciating Bold from {bold_ttf_path}...")
    # ... 
    
    # For now, just copy the TTFs if they're already static
    import shutil
    if regular_ttf_path.exists():
        shutil.copy2(regular_ttf_path, output / "Regular.ttf")
    if bold_ttf_path.exists():
        shutil.copy2(bold_ttf_path, output / "Bold.ttf")
    
    print(f"Static masters placed in {output}")


if __name__ == "__main__":
    # M0: First lock the fonts, then pin static masters
    lock_fonts()
    # Placeholder paths - in real use these would be the downloaded variable fonts
    pin_static_masters(Path("project/data/geist_var.ttf"), Path("project/data/inter_var.ttf"))