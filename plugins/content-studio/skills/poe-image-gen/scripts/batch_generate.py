import argparse
import json
import sys
import os
import time

# Import generate_image function from generate_image.py
from generate_image import generate_image

def batch_generate_images(prompts, aspect_ratio="9:16", web_search=False, image_size=None, output_json=None):
    """
    Generate multiple images from a list of prompts.

    Args:
        prompts: List of prompt strings
        aspect_ratio: Aspect ratio for all images
        web_search: Enable web search for all images
        image_size: Image size (e.g., "4K" for high resolution)
        output_json: Optional path to save results as JSON

    Returns:
        List of result dictionaries
    """
    results = []

    total = len(prompts)
    print(f"Starting batch generation of {total} images...", file=sys.stderr)
    size_info = f", image_size={image_size}" if image_size else ""
    print(f"Configuration: aspect_ratio={aspect_ratio}, web_search={web_search}{size_info}", file=sys.stderr)
    print("-" * 60, file=sys.stderr)

    for i, prompt in enumerate(prompts, 1):
        print(f"\n[{i}/{total}] Processing: {prompt[:60]}...", file=sys.stderr)

        try:
            file_path = generate_image(prompt, aspect_ratio, web_search, image_size)

            result = {
                "index": i,
                "prompt": prompt,
                "status": "success",
                "file_path": file_path,
                "timestamp": int(time.time())
            }
            results.append(result)

            print(f"[{i}/{total}] Success: {file_path}", file=sys.stderr)

        except Exception as e:
            result = {
                "index": i,
                "prompt": prompt,
                "status": "failed",
                "error": str(e),
                "timestamp": int(time.time())
            }
            results.append(result)

            print(f"[{i}/{total}] Failed: {e}", file=sys.stderr)

        # Small delay between requests to avoid rate limiting
        if i < total:
            time.sleep(1)

    # Print summary
    print("\n" + "=" * 60, file=sys.stderr)
    print("Batch Generation Summary:", file=sys.stderr)
    print("=" * 60, file=sys.stderr)

    successful = sum(1 for r in results if r["status"] == "success")
    failed = sum(1 for r in results if r["status"] == "failed")

    print(f"Total: {total}", file=sys.stderr)
    print(f"Successful: {successful}", file=sys.stderr)
    print(f"Failed: {failed}", file=sys.stderr)

    # Save to JSON if requested
    if output_json:
        try:
            with open(output_json, 'w', encoding='utf-8') as f:
                json.dump(results, f, ensure_ascii=False, indent=2)
            print(f"\nResults saved to: {output_json}", file=sys.stderr)
        except Exception as e:
            print(f"\nError saving results to JSON: {e}", file=sys.stderr)

    return results

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Batch generate images using POE nano-banana-pro model")
    parser.add_argument("--prompts_file", type=str, required=True,
                        help="Path to JSON file containing prompts")
    parser.add_argument("--aspect_ratio", type=str, default="9:16",
                        help="Aspect ratio for all images: 1:1, 16:9, 9:16, 4:3, 3:4, 21:9, etc.")
    parser.add_argument("--web_search", action="store_true",
                        help="Enable web search for all images")
    parser.add_argument("--image_size", type=str, choices=["4K"],
                        help="Image size: 4K for high resolution (higher quality, larger file)")
    parser.add_argument("--output_json", type=str,
                        help="Path to save results as JSON file")

    args = parser.parse_args()

    # Load prompts from file
    try:
        with open(args.prompts_file, 'r', encoding='utf-8') as f:
            data = json.load(f)

        # Handle both array format and object with "prompts" key
        if isinstance(data, list):
            prompts = data
        elif isinstance(data, dict) and "prompts" in data:
            prompts = data["prompts"]
        else:
            print("Error: Invalid prompts file format.", file=sys.stderr)
            print("Expected JSON array or object with 'prompts' key.", file=sys.stderr)
            sys.exit(1)

        if not prompts:
            print("Error: No prompts found in file.", file=sys.stderr)
            sys.exit(1)

    except FileNotFoundError:
        print(f"Error: File not found: {args.prompts_file}", file=sys.stderr)
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(f"Error: Invalid JSON in file: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error reading prompts file: {e}", file=sys.stderr)
        sys.exit(1)

    # Run batch generation
    results = batch_generate_images(
        prompts,
        aspect_ratio=args.aspect_ratio,
        web_search=args.web_search,
        image_size=args.image_size,
        output_json=args.output_json
    )

    # Print file paths of successful generations
    print("\nGenerated files:", file=sys.stderr)
    for result in results:
        if result["status"] == "success":
            print(result["file_path"])
