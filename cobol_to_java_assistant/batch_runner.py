"""
batch_runner.py
===============
CLI script to process a folder of .cbl/.cob files.
Generates an indexed Markdown report for each file and a global manifest.json.

Usage
-----
    python batch_runner.py <input_folder> <output_folder>
"""

import os
import sys
import json
import time
import argparse
from pathlib import Path

from assistant import analyze_cobol, LLMError, ConfigError

def process_file(file_path: Path) -> dict:
    print(f"Processing {file_path.name}...")
    try:
        content = file_path.read_text(encoding="utf-8")
        result = analyze_cobol(content)
        return {
            "file": file_path.name,
            "status": "success",
            "summary": result.get("summary", ""),
            "java_code": result.get("java_code", ""),
            "migration_notes": result.get("migration_notes", []),
            "test_recommendations": result.get("test_recommendations", [])
        }
    except Exception as e:
        print(f"Error processing {file_path.name}: {e}")
        return {
            "file": file_path.name,
            "status": "error",
            "error_message": str(e)
        }

def write_markdown_report(result: dict, out_file: Path):
    if result["status"] == "error":
        out_file.write_text(f"# Error processing {result['file']}\n\n{result['error_message']}", encoding="utf-8")
        return

    report = f"# COBOL to Java Migration Report: {result['file']}\n\n"
    
    report += "## 1. Summary\n\n"
    report += f"{result['summary']}\n\n"
    
    report += "## 2. Java Rewrite\n\n"
    report += "```java\n"
    report += f"{result['java_code']}\n"
    report += "```\n\n"
    
    report += "## 3. Migration Notes\n\n"
    for note in result['migration_notes']:
        report += f"- {note}\n"
    report += "\n"
    
    report += "## 4. Test Recommendations\n\n"
    for test in result['test_recommendations']:
        report += f"- {test}\n"
    report += "\n"

    out_file.write_text(report, encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description="Batch COBOL to Java Migration Runner")
    parser.add_argument("input_dir", help="Directory containing .cbl or .cob files")
    parser.add_argument("output_dir", help="Directory to save generated reports")
    
    args = parser.parse_args()
    
    input_dir = Path(args.input_dir)
    output_dir = Path(args.output_dir)
    
    if not input_dir.is_dir():
        print(f"Error: Input directory {input_dir} does not exist.")
        sys.exit(1)
        
    output_dir.mkdir(parents=True, exist_ok=True)
    
    cobol_files = list(input_dir.glob("*.cbl")) + list(input_dir.glob("*.cob"))
    if not cobol_files:
        print(f"No COBOL files found in {input_dir}.")
        sys.exit(0)
        
    print(f"Found {len(cobol_files)} COBOL files. Starting batch processing...\n")
    
    manifest = {
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "total_files": len(cobol_files),
        "successful": 0,
        "failed": 0,
        "results": []
    }
    
    for cbl_file in cobol_files:
        result = process_file(cbl_file)
        
        # Save individual markdown report
        md_filename = cbl_file.stem + "_migration_report.md"
        out_md_path = output_dir / md_filename
        write_markdown_report(result, out_md_path)
        
        # Add to manifest
        manifest_entry = {
            "original_file": cbl_file.name,
            "report_file": md_filename,
            "status": result["status"]
        }
        
        if result["status"] == "success":
            manifest["successful"] += 1
            manifest_entry["summary_preview"] = result["summary"][:100] + "..." if len(result["summary"]) > 100 else result["summary"]
        else:
            manifest["failed"] += 1
            manifest_entry["error"] = result["error_message"]
            
        manifest["results"].append(manifest_entry)
        
        # Rate limit to avoid API hitting limits
        time.sleep(2)
        
    # Write manifest
    manifest_path = output_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    
    print(f"\nBatch processing complete. Reports saved to {output_dir}")
    print(f"Success: {manifest['successful']}, Failed: {manifest['failed']}")


if __name__ == "__main__":
    main()
