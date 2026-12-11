"""Measure publicly downloaded UF and FSU catalog PDFs without exporting their text."""

import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re


def inspect_catalog(path, source, fitz):
    with fitz.open(path) as document:
        sections = [page for _, title, page in document.get_toc() if title.strip() == "Accounting"]
        start = max(sections)
        samples = [
            (page.number + 1, page.get_text("text"))
            for page in document.pages(start - 1, min(start + 6, len(document)))
        ]
        return {
            "provider": path.stem.split("-", 1)[0],
            "edition": path.stem.split("-", 1)[1],
            "source": source,
            "catalog_pages": len(document),
            "accounting_bookmark_page": start,
            "pages_sampled": len(samples),
            "course_reference_pages": [
                page for page, text in samples if re.search(r"\bACG\s*2021\b", text)
            ],
            "control_character_pages": [
                page for page, text in samples if re.search(r"[\x00-\x08\x0e-\x1f]", text)
            ],
            "pdf_sha256": sha256(path.read_bytes()).hexdigest(),
            "pdf_bytes": path.stat().st_size,
            "local_file_modification_utc": datetime.fromtimestamp(
                path.stat().st_mtime, timezone.utc
            ).isoformat(timespec="seconds"),
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf_directory", type=Path)
    parser.add_argument("source_list", type=Path, help="Tab-separated institution, edition, official URL")
    args = parser.parse_args()

    import fitz

    sources = [line.split("\t") for line in args.source_list.read_text().splitlines()]
    catalogs = [
        inspect_catalog(args.pdf_directory / f"{provider}-{edition}.pdf", url, fitz)
        for provider, edition, url in sources
    ]
    print(json.dumps({"parser": f"PyMuPDF {fitz.VersionBind}", "catalogs": catalogs}, indent=2))


if __name__ == "__main__":
    main()
