import argparse
import urllib.request
import urllib.error
import json
import os
import time
import sys

def generate_image(prompt, aspect_ratio="9:16", web_search=False, image_size=None):
    # Get API key from environment
    api_key = os.environ.get("POE_API_KEY")
    if not api_key:
        print("Error: POE_API_KEY environment variable not set.", file=sys.stderr)
        print("Please set it with: export POE_API_KEY='your_api_key'", file=sys.stderr)
        sys.exit(1)

    url = "https://api.poe.com/v1/chat/completions"

    # Build extra_body with optional parameters
    extra_body = {
        "image_only": True,
        "web_search": web_search,
        "aspect_ratio": aspect_ratio
    }

    # Add image_size if specified (4K for high quality)
    if image_size:
        extra_body["image_size"] = image_size

    payload = {
        "model": "nano-banana-pro",
        "messages": [
            {
                "role": "user",
                "content": prompt
            }
        ],
        "extra_body": extra_body
    }

    headers = {
        'Content-Type': 'application/json',
        'Authorization': f'Bearer {api_key}'
    }

    try:
        data = json.dumps(payload).encode('utf-8')
        req = urllib.request.Request(url, data=data, headers=headers)

        print(f"Generating image with POE nano-banana-pro...", file=sys.stderr)
        size_info = f", Image size: {image_size}" if image_size else ""
        print(f"Aspect ratio: {aspect_ratio}, Web search: {web_search}{size_info}", file=sys.stderr)

        with urllib.request.urlopen(req) as response:
            response_body = response.read()
            result = json.loads(response_body)

            # Print metadata
            if "usage" in result:
                usage = result["usage"]
                print(f"Token Usage: {json.dumps(usage, ensure_ascii=False)}", file=sys.stderr)

            # Parse response to find image
            if "choices" in result and len(result["choices"]) > 0:
                choice = result["choices"][0]
                message = choice.get("message", {})
                content = message.get("content", "")

                # POE API may return image URL or base64 data in different formats
                # Try to extract image URL from content
                image_url = None

                # Check if content contains URL
                if content and ("http://" in content or "https://" in content):
                    # Extract URL from markdown or plain text
                    import re
                    # POE returns URLs without file extensions, so match any URL pattern
                    # Match URLs in markdown format or standalone
                    url_pattern = r'https?://[^\s\)\]]+(?:\?[^\s\)]*)?'
                    urls = re.findall(url_pattern, content)
                    if urls:
                        # Prefer poecdn URLs if multiple URLs exist
                        poe_urls = [u for u in urls if 'poecdn.net' in u]
                        image_url = poe_urls[0] if poe_urls else urls[0]

                if image_url:
                    # Download image from URL
                    print(f"Downloading image from: {image_url}", file=sys.stderr)

                    # Add headers to avoid 403 errors from CDN
                    image_req = urllib.request.Request(
                        image_url,
                        headers={
                            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36',
                            'Referer': 'https://poe.com/'
                        }
                    )
                    with urllib.request.urlopen(image_req) as img_response:
                        image_data = img_response.read()

                    # Create output directory
                    script_dir = os.path.dirname(os.path.abspath(__file__))
                    output_dir = os.path.join(script_dir, "output")
                    if not os.path.exists(output_dir):
                        os.makedirs(output_dir)

                    # Generate filename
                    timestamp = int(time.time())
                    filename = f"poe_image_{timestamp}.png"
                    file_path = os.path.join(output_dir, filename)

                    # Save image
                    with open(file_path, "wb") as f:
                        f.write(image_data)

                    print(f"Image saved successfully!", file=sys.stderr)
                    print(file_path)
                    return file_path
                else:
                    print("Error: No image URL found in response.", file=sys.stderr)
                    print(f"Response content: {content}", file=sys.stderr)
                    print(f"Full response: {json.dumps(result, ensure_ascii=False, indent=2)}", file=sys.stderr)
            else:
                print("Error: No choices found in response.", file=sys.stderr)
                print(f"Response: {json.dumps(result, ensure_ascii=False, indent=2)}", file=sys.stderr)

    except urllib.error.HTTPError as e:
        print(f"HTTP Error: {e.code} {e.reason}", file=sys.stderr)
        try:
            error_body = e.read().decode()
            print(f"Error details: {error_body}", file=sys.stderr)
        except:
            pass
    except urllib.error.URLError as e:
        print(f"URL Error: {e.reason}", file=sys.stderr)
    except Exception as e:
        print(f"An error occurred: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc(file=sys.stderr)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate image using POE nano-banana-pro model")
    parser.add_argument("prompt", type=str, nargs='?', help="The prompt to generate image for")
    parser.add_argument("--prompt_file", type=str, help="Path to a file containing the prompt")
    parser.add_argument("--aspect_ratio", type=str, default="9:16",
                        help="Aspect ratio: 1:1, 16:9, 9:16, 4:3, 3:4, 21:9, etc.")
    parser.add_argument("--web_search", action="store_true",
                        help="Enable web search for better context")
    parser.add_argument("--image_size", type=str, choices=["4K"],
                        help="Image size: 4K for high resolution (higher quality, larger file)")

    args = parser.parse_args()

    prompt = args.prompt
    if args.prompt_file:
        try:
            with open(args.prompt_file, 'r', encoding='utf-8') as f:
                prompt = f.read().strip()
        except Exception as e:
            print(f"Error reading prompt file: {e}", file=sys.stderr)
            sys.exit(1)

    if not prompt:
        print("Error: No prompt provided. Use positional argument or --prompt_file.", file=sys.stderr)
        parser.print_help()
        sys.exit(1)

    generate_image(prompt, args.aspect_ratio, args.web_search, args.image_size)
