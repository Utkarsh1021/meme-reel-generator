# Meme Reel Generator 🎬

Generates a programmer joke with Gemini AI, burns it onto a meme video, and saves the result. You post it manually to Instagram.

## Setup (5 minutes)

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Install ffmpeg
- **macOS:** `brew install ffmpeg`
- **Ubuntu:** `sudo apt install ffmpeg`
- **Windows:** Download from https://www.gyan.dev/ffmpeg/builds/ → extract → add to PATH

### 3. Get a free Gemini API key
Go to https://aistudio.google.com/app/apikey → Create API Key

### 4. Configure
```bash
cp .env.example .env
# Open .env and paste your GEMINI_API_KEY
```

### 5. Add meme videos
Drop 2–3 `.mp4` files into the `meme_videos/` folder.
- Vertical 9:16 (1080×1920) works best for Reels
- Good sources: giphy.com, imgflip.com, or your own clips

### 6. Run
```bash
python post_reel.py
```

The output folder opens automatically. Grab the video and post to Instagram!

## Folder structure
```
meme_reel/
├── post_reel.py       ← run this
├── requirements.txt
├── .env               ← your keys (don't share this)
├── meme_videos/       ← put your .mp4 templates here
└── output/            ← generated reels land here
```

## Tips
- Add more videos to `meme_videos/` for more variety — one is picked randomly each run
- Set `FONT_PATH` in `.env` to a bold `.ttf` (e.g. Impact) for better-looking text
- Run it whenever you want a fresh reel — takes ~10 seconds
