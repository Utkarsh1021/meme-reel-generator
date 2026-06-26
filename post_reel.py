#!/usr/bin/env python3
"""
Meme Reel Generator
Generates a programmer joke via Gemini, overlays it on a random meme video.
Output saved to output/ — post manually to Instagram.
"""

import os, sys, random, textwrap, requests, subprocess, shutil
from pathlib import Path
from datetime import datetime
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

GEMINI_API_KEY  = os.environ.get("GEMINI_API_KEY", "")
MEME_VIDEOS_DIR = Path(__file__).parent / "meme_videos"
OUTPUT_DIR      = Path(__file__).parent / "output"
FONT_PATH       = os.environ.get("FONT_PATH", "")

OUTPUT_DIR.mkdir(exist_ok=True)

CATEGORY_PROMPTS = {
    "developer": """
You generate extremely funny, painfully relatable developer meme captions.

Context:
The video shows someone dancing, celebrating, or acting confident —
but they have caused absolute chaos (bugs, outages, bad deploys, etc).

Style:
- internet-native humor
- specific, realistic dev scenarios
- feels like "this has definitely happened to me"
- dry, sarcastic, unhinged

Structure:
- one line only
- no quotes, no hashtags, no explanation

Humor rules:
- the action should be obviously terrible
- the tone should feel like proud celebration / victory
- contrast between confidence vs disaster is key
- escalate the stupidity or consequences

Avoid:
- generic phrases like "and it worked somehow"
- safe or obvious jokes

Good domains to use:
- production deploys
- deleting or corrupting data
- async / race conditions
- caching bugs
- environment variables
- authentication issues
- git disasters
- microservices complexity
- quick fixes that become permanent
- using obviously bad ways to achieve something
- things like doing stuff on frontend that is supposed to be done on the backend
- things like me after [doing thing] or telling the team [stuff] after [doing stuff]

Now generate ONE new caption.
""",
    "gaming": """
You generate extremely funny, painfully relatable gaming meme captions.

Context:
The video shows someone dancing, celebrating, or acting confident —
but they have just experienced a catastrophic fail in-game.

Style:
- gamer-native humor
- specific, realistic gaming scenarios
- feels like "this is literally me"
- high energy, sarcastic, chaotic

Structure:
- one line only
- no quotes, no hashtags, no explanation

Humor rules:
- the action should be an obvious fail or a massive miscalculation
- the tone should be "I'm a pro" or "perfect strategy"
- contrast between the confidence and the actual result is key

Good domains to use:
- missing an easy shot/jump
- getting 360-noscoped while feeling dominant
- "perfect" strategies that lead to a team wipe
- lag spikes at the worst possible moment
- accidentally using an ultimate on a wall
- thinking you're safe but you're actually in the red zone
- me after [gaming achievement that actually failed]

Now generate ONE new caption.
""",
    "football": """
You generate extremely funny, relatable football (soccer) meme captions.

Context:
The video shows someone celebrating or acting confident —
but it represents a total disaster on the pitch or a tactical failure.

Style:
- football twitter / social media humor
- specific, realistic football scenarios
- a mix of irony and genuine pain

Structure:
- one line only
- no quotes, no hashtags, no explanation

Humor rules:
- contrast between the confidence and the reality of the match
- focus on the absurdity of "tactical masterclasses" or "GOAT" moments that fail

Good domains to use:
- missing a wide-open goal from 2 yards
- VAR overturning a perfect goal
- a "tactical masterclass" resulting in a 4-0 loss
- a high-priced transfer flop
- thinking you've won the league in February
- me after [footballing disaster]

Now generate ONE new caption.
""",
    "heartbroken": """
You generate short, evocative, and melancholic poetry for heartbroken souls in Hinglish.

Context:
The video shows a mood of reflection or longing.

Style:
- Language: Hinglish (Hindi language written in English/Roman alphabet)
- poetic, sorrowful, atmospheric
- feels like a midnight thought or a forgotten letter
- punchy but deeply emotional

Structure:
- one line only
- no quotes, no hashtags, no explanation

Directives:
- focus on the void, the silence, and the weight of memories
- avoid clichés; use sharp, unexpected imagery of loss

Now generate ONE short line of heartbroken poetry in Hinglish.
""",
    "verse": """
You generate rhythmic, observant short-form poetry about the ironies of modern life in Hinglish.

Context:
The video shows a general mood of observation or irony.

Style:
- Language: Hinglish (Hindi language written in English/Roman alphabet)
- rhythmic, witty, slightly cynical
- a mix of traditional verse feel and modern subject matter

Structure:
- one line only
- no quotes, no hashtags, no explanation

Directives:
- observe the contradictions of the digital age
- use a light meter/rhyme if it fits in one line

Now generate ONE line of observational verse in Hinglish.
""",
    "lyric": """
You generate imagery-heavy, flowing lyric poetry focused on intense emotion and nature in Hinglish.

Context:
The video shows a beautiful or intense atmosphere.

Style:
- Language: Hinglish (Hindi language written in English/Roman alphabet)
- romantic, sweeping, highly descriptive
- focuses on the senses and longing

Structure:
- one line only
- no quotes, no hashtags, no explanation

Directives:
- use vivid metaphors
- focus on longing, beauty, and the ephemeral nature of time

Now generate ONE evocative lyric line in Hinglish.
""",
    "adult": """
You generate cheeky, suggestive, and relatable adult humor.

Context:
The video shows someone acting confident or playful.

Style:
- edgy, suggestive but not explicit
- focuses on the ironies of dating, marriage, and adult life
- "knowing" humor that adults get

Structure:
- one line only
- no quotes, no hashtags, no explanation

Humor rules:
- focus on the "expected" vs "reality" of intimacy and adult relationships
- keep it spicy but clever

Good domains:
- the struggle of keeping the bedroom "active"
- dating app expectations vs reality
- the mundane horrors of shared domestic adult life
- me after [adult relationship scenario]

Now generate ONE cheeky adult caption.
""",
}



def generate_joke(category: str = "developer") -> str:
    if not GEMINI_API_KEY:
        raise ValueError("GEMINI_API_KEY not set. Add it to your .env file.")

    url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent"
    
    headers = {
        "Content-Type": "application/json",
        "X-goog-api-key": GEMINI_API_KEY
    }
    
    prompt = CATEGORY_PROMPTS.get(category, CATEGORY_PROMPTS["developer"])
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 1.3}
    }

    # Retry logic
    max_retries = 3
    for attempt in range(max_retries):
        try:
            resp = requests.post(url, headers=headers, json=payload, timeout=15)
            resp.raise_for_status()
            
            response_data = resp.json()
            # Debug: print full response if something seems wrong
            if "candidates" not in response_data or not response_data["candidates"]:
                print(f"[Debug] Full response: {response_data}")
                raise RuntimeError("No candidates in response")
            
            joke = response_data["candidates"][0]["content"]["parts"][0]["text"].strip()
            print(f"[Gemini]  {joke}")
            return joke
        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 429:
                if attempt < max_retries - 1:
                    wait_time = (attempt + 1) * 2
                    print(f"[Retry]   Rate limited, waiting {wait_time}s before retry {attempt + 2}/{max_retries}...")
                    import time
                    time.sleep(wait_time)
                else:
                    raise RuntimeError("Rate limit exceeded. Please wait a few minutes and try again.")
            else:
                raise


def overlay_text(input_path: Path, joke: str, output_path: Path) -> Path:
    if not shutil.which("ffmpeg"):
        raise RuntimeError(
            "ffmpeg not found.\n"
            "  macOS:   brew install ffmpeg\n"
            "  Ubuntu:  sudo apt install ffmpeg\n"
            "  Windows: https://www.gyan.dev/ffmpeg/builds/"
        )

    print("[Processing] Adding text overlay...")
    
    # Open video
    cap = cv2.VideoCapture(str(input_path))
    fps = cap.get(cv2.CAP_PROP_FPS)
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    
    # Create temporary video file without audio
    temp_video = output_path.with_suffix('.temp.mp4')
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(str(temp_video), fourcc, fps, (width, height))
    
    # Load font
    font_size = 30
    try:
        if FONT_PATH and Path(FONT_PATH).exists():
            font = ImageFont.truetype(FONT_PATH, font_size)
        else:
            # Try common system fonts on macOS
            system_fonts = [
                "/System/Library/Fonts/Helvetica.ttc",
                "/System/Library/Fonts/SFNSDisplay.ttf",
                "/Library/Fonts/Arial.ttf",
                "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
            ]
            font = None
            for font_path in system_fonts:
                if Path(font_path).exists():
                    font = ImageFont.truetype(font_path, font_size)
                    break
            if font is None:
                raise RuntimeError("No TrueType font found. Please set FONT_PATH in .env")
    except Exception as e:
        print(f"[Warning] Font loading failed: {e}")
        raise RuntimeError("Could not load font. Please download a .ttf font and set FONT_PATH in .env")
    
    # Break text into lines with max 5 words per line
    words = joke.split()
    lines = []
    current_line = []
    
    for word in words:
        current_line.append(word)
        if len(current_line) >= 5:
            lines.append(" ".join(current_line))
            current_line = []
    
    if current_line:
        lines.append(" ".join(current_line))
    
    wrapped = "\n".join(lines)
    
    frame_count = 0
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        
        # Convert to PIL Image
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        pil_img = Image.fromarray(frame_rgb)
        draw = ImageDraw.Draw(pil_img)
        
        # Calculate text position (centered, lower)
        bbox = draw.textbbox((0, 0), wrapped, font=font)
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]
        x = (width - text_width) // 2
        y = int(height * 0.15)
        
        # Draw shadow
        draw.text((x+2, y+2), wrapped, font=font, fill=(0, 0, 0, 140), align='center')
        # Draw main text
        draw.text((x, y), wrapped, font=font, fill=(255, 255, 255, 255), align='center')
        
        # Convert back to OpenCV
        frame_with_text = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)
        out.write(frame_with_text)
        
        frame_count += 1
        if frame_count % 30 == 0:
            print(f"  Progress: {frame_count}/{total_frames} frames")
    
    cap.release()
    out.release()
    
    print("[ffmpeg]  Merging audio...")
    # Merge audio from original video
    cmd = [
        "ffmpeg", "-y",
        "-i", str(temp_video),
        "-i", str(input_path),
        "-c:v", "libx264", "-preset", "fast", "-crf", "23",
        "-c:a", "aac", "-b:a", "128k",
        "-map", "0:v:0", "-map", "1:a:0?",
        "-movflags", "+faststart",
        "-shortest",
        str(output_path)
    ]
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    temp_video.unlink(missing_ok=True)
    
    if result.returncode != 0:
        print(result.stderr[-1500:])
        raise RuntimeError("ffmpeg failed — see error above.")
    
    return output_path


def main():
    print("=" * 50)
    print(f"  Meme Reel Generator  |  {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print("=" * 50)

    videos = list(MEME_VIDEOS_DIR.glob("*.mp4"))
    if not videos:
        print(f"\n[Error] No .mp4 files found in {MEME_VIDEOS_DIR}/")
        print("  Add at least one meme video there and re-run.")
        sys.exit(1)

    # Sort videos by name for consistent ordering
    videos.sort(key=lambda x: x.name)

    # Ask if user wants to generate or use custom joke
    print("\n🎭 Joke source:")
    print("  1. Generate with AI")
    print("  2. Use custom joke")
    
    while True:
        mode = input("\nSelect mode (1/2): ").strip()
        if mode in ['1', '2']:
            break
        print("Please enter 1 or 2")
    
    if mode == '2':
        # Custom joke mode
        joke = input("\n✏️  Enter your custom joke: ").strip()
        while not joke:
            print("Joke cannot be empty")
            joke = input("✏️  Enter your custom joke: ").strip()
        print(f"\n✅ Using: {joke}")
    else:
        # AI generation mode with approval loop

        # Category selection
        categories = list(CATEGORY_PROMPTS.keys())
        print("\n🎯 Choose a category:")
        for idx, cat in enumerate(categories, 1):
            print(f"  {idx}. {cat.capitalize()}")

        while True:
            cat_choice = input(f"\nSelect category (1-{len(categories)}): ").strip()
            try:
                cat_idx = int(cat_choice) - 1
                if 0 <= cat_idx < len(categories):
                    selected_category = categories[cat_idx]
                    print(f"✅ Category: {selected_category.capitalize()}")
                    break
                else:
                    print(f"Please enter a number between 1 and {len(categories)}")
            except ValueError:
                print("Please enter a valid number")

        while True:
            joke = generate_joke(selected_category)
            print(f"\n💬 Joke: {joke}")

            response = input("\nUse this joke? (y/n/e): ").strip().lower()

            if response == 'y':
                break
            elif response == 'n':
                print("\n🔄 Generating new joke...\n")
                continue
            elif response == 'e':
                edited_joke = input("\n✏️  Enter your edited joke: ").strip()
                if edited_joke:
                    joke = edited_joke
                    print(f"\n✅ Using: {joke}")
                    break
                else:
                    print("Joke cannot be empty, try again")
            else:
                print("Please enter 'y' (yes), 'n' (new), or 'e' (edit)")
    
    # Show available videos
    print(f"\n📹 Available videos ({len(videos)} found):")
    print("  0. 🎲 Random Video")
    for idx, video in enumerate(videos, 1):
        print(f"  {idx}. {video.name}")

    # Let user choose video
    while True:
        try:
            choice = input(f"\nSelect video (0-{len(videos)}): ").strip()
            choice_val = int(choice)

            if choice_val == 0:
                chosen = random.choice(videos)
                print(f"[Video]   🎲 Randomly picked: {chosen.name}")
                break
            elif 1 <= choice_val <= len(videos):
                chosen = videos[choice_val - 1]
                print(f"[Video]   {chosen.name}")
                break
            else:
                print(f"Please enter a number between 0 and {len(videos)}")
        except ValueError:
            print("Please enter a valid number")

    timestamp   = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_path = OUTPUT_DIR / f"reel_{timestamp}.mp4"
    overlay_text(chosen, joke, output_path)

    print(f"\n✅  Saved → {output_path}")
    print("   Upload this to Instagram as a Reel!")

    # Auto-open the output folder
    if sys.platform == "darwin":
        subprocess.run(["open", str(OUTPUT_DIR)])
    elif sys.platform == "win32":
        subprocess.run(["explorer", str(OUTPUT_DIR)])
    elif sys.platform.startswith("linux"):
        subprocess.run(["xdg-open", str(OUTPUT_DIR)])


if __name__ == "__main__":
    main()
