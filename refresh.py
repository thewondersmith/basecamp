import os, json, requests
from datetime import datetime

YOUTUBE_KEY   = os.environ["YOUTUBE_API_KEY"]
ANTHROPIC_KEY = os.environ["ANTHROPIC_API_KEY"]

# ── REGULAR CHANNELS (activities API, 1 unit each) ────────────────────────
CHANNEL_IDS = [
    "UCsXVk37bltHxD1rDPwtNM8Q",  # Kurzgesagt
    "UCsooa4yRKGN_zEE8iknghZA",  # TED-Ed
    "UCY1kMZp36IQSyNx_9h4mpCg",  # Mark Rober
    "UC6107grRI4m0o2-emgoDnAA",  # SmarterEveryDay
    "UCHnyfMqiRRG1u-2MsSQLbXA",  # Veritasium
    "UCo8bcnLyZH8tBIH9V1mLgqQ",  # TheOdd1sOut
    "UCRFIPG2u1DxKLNuE3y2SjHA",  # SciShow Kids
    "UC6nSFpj9HTCZ5t-N3Rm3-HA",  # Vsauce
    "UCUHW94eEFW7hkUMVaZz4eDg",  # MinutePhysics
    "UCeiYXex_fwgYDonaTcSIk6w",  # MinuteEarth
    "UCBa659QWEk1AI4Tg--mrJ2A",  # Tom Scott
    "UCoookXUzPciGrEZEXmh4Jjg",  # Sesame Street
    "UCPlwvN0w4qFSP1FllALB92w",  # Numberblocks
    "UCfPyVJEBD7Di1YYjTdS2v8g",  # Homeschool Pop
    "UC5XMF3Inoi8R9nSI8ChOsdQ",  # Art for Kids Hub
    "UC5uIZ2KOZZeQDQo_Gsi_qbQ",  # Cosmic Kids Yoga
    "UCXVCgDuD_QCkI7gTKU7-tpg",  # Nat Geo Kids
    "UCxEmDFo1yUbbxjEb9RjitVA",  # Wild Kratts
    "UC6USPnJ8bCWGnR9TuDLuaKA",  # Simple History
    "UCP-Ng5SXUEt0VE-TXqRdL6g",  # LEGO
    "UCMOqf8ab-42UUQIdVoKwjlQ",  # Practical Engineering
    "UCAgIIvpEGwYe6YBxpq_GAhg",  # Design Squad Global
    "UCFpEwFz8VFMBEiBzIggUG8g",  # Royal Opera House
    "UC5uIZ2KOZZeQDQo_Gsi_qbQ",  # Cosmic Kids
]

# Removed: three IDs labelled Peekaboo Kidz, How To Cook That and Epic Gardening
# really pointed at The Yogscast, The Verge and You Suck At Cooking.

# Channels made for children: still allowed in when the AI filter is unavailable.
KIDS_CHANNELS = {
    "SciShow Kids", "Sesame Street", "Numberblocks", "Homeschool Pop",
    "Art for Kids Hub", "Cosmic Kids Yoga", "Nat Geo Kids", "Wild Kratts",
    "Design Squad",
}

FILTER_MODEL = "claude-sonnet-5-5"

# ── POP ARTISTS (search API, 100 units each) ─────────────────────────────
# Specific songs to always include
SPECIFIC_SONGS = [
    "Lady Gaga Angel Down official",
    "Ghost and Pals Amygdala Ragdoll official",
]

POP_ARTISTS = [
    "Taylor Swift",
    "Sabrina Carpenter",
    "Olivia Rodrigo",
    "Ariana Grande",
    "Dua Lipa",
    "Billie Eilish",
    "Katy Perry",
    "Meghan Trainor",
    "Ghost and Pals",  # Amygdala's Ragdoll etc
    "Lady Gaga",  # Angel Down etc
    "Brave Wilderness",
]


def fetch_channel_videos(channel_id):
    """Activities endpoint — 1 unit."""
    try:
        url = (
            f"https://www.googleapis.com/youtube/v3/activities"
            f"?part=snippet,contentDetails"
            f"&channelId={channel_id}"
            f"&maxResults=25"
            f"&type=upload"
            f"&key={YOUTUBE_KEY}"
        )
        r = requests.get(url, timeout=15)
        if not r.ok:
            print(f"    HTTP {r.status_code}")
            return []
        data = r.json()
        if "error" in data:
            print(f"    API error: {data['error'].get('message','')}")
            return []
        videos = []
        for item in data.get("items", []):
            vid = item.get("contentDetails", {}).get("upload", {}).get("videoId")
            snippet = item.get("snippet", {})
            title = snippet.get("title", "")
            channel = snippet.get("channelTitle", "")
            if not vid or not title:
                continue
            if is_short(title):
                continue
            videos.append({
                "id": vid,
                "title": title,
                "channel": channel,
                "thumb": f"https://img.youtube.com/vi/{vid}/mqdefault.jpg",
            })
        return videos
    except Exception as e:
        print(f"    error: {e}")
        return []


def fetch_artist_videos(artist_name):
    """Search endpoint — 100 units. Tags results as music=True."""
    is_music = artist_name != "Brave Wilderness"
    try:
        # Search for the artist's official videos
        query = f"{artist_name} official music video" if is_music else artist_name
        url = (
            f"https://www.googleapis.com/youtube/v3/search"
            f"?part=snippet"
            f"&q={requests.utils.quote(query)}"
            f"&type=video"
            f"&order=date"
            f"&maxResults=15"
            f"&key={YOUTUBE_KEY}"
        )
        r = requests.get(url, timeout=15)
        if not r.ok:
            print(f"    HTTP {r.status_code}")
            return []
        data = r.json()
        if "error" in data:
            print(f"    API error: {data['error'].get('message','')}")
            return []
        videos = []
        for item in data.get("items", []):
            vid = item.get("id", {}).get("videoId")
            snippet = item.get("snippet", {})
            title = snippet.get("title", "")
            channel = snippet.get("channelTitle", "")
            if not vid or not title:
                continue
            if is_short(title):
                continue
            # Search also returns re-uploads and fan clips; keep only the real channel
            if not is_music and channel != artist_name:
                continue
            entry = {
                "id": vid,
                "title": title,
                "channel": channel,
                "thumb": f"https://img.youtube.com/vi/{vid}/mqdefault.jpg",
            }
            if is_music:
                entry["music"] = True
            videos.append(entry)
        return videos
    except Exception as e:
        print(f"    error: {e}")
        return []


def is_short(title):
    t = title.lower()
    return any(x in t for x in ["#shorts", "#short", "shorts"])


def load_json(path, default):
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


PROMPT = (
    "You are the safety filter for a video site used by kids aged 7-9 without an adult "
    "beside them. Judge each video by its title and channel. If you are unsure, reject it.\n"
    "APPROVE: science, nature, math, history, humor, animation, crafts, animals, space, "
    "experiments, geography, storytelling, art, yoga, food, plants, gardening, cooking, "
    "coding, technology, engineering, ballet, dance, wildlife, and clean pop songs by "
    "Taylor Swift, Sabrina Carpenter, Olivia Rodrigo, Ariana Grande, Katy Perry, "
    "Billie Eilish, Dua Lipa, Meghan Trainor and Lady Gaga\n"
    "REJECT, even from a science or education channel: drugs, alcohol, death and dying, "
    "cancer, frightening diseases, mental illness, weight loss, sex, reproduction, swearing, "
    "horror, war, crime, cults, weapons or explosives, real violence, politics, "
    "religious content, dangerous challenges, rage content, adult gaming, toy unboxing hauls\n"
    "REJECT in music: songs with explicit, sexual or drug lyrics, celebrity gossip or dating "
    "news, fan edits, horror or anime edits, and vague titles that don't name a song\n"
    "ALWAYS APPROVE the songs themselves: Lady Gaga Angel Down, Ghost and Pals, Amygdala's "
    "Rag Doll. Still reject gossip, edits, swearing or content warnings in their titles.\n"
)


def ask_claude(batch):
    """Return the set of approved positions. Raises if there is no usable answer."""
    items = [{"i": j, "title": v["title"], "channel": v["channel"]}
             for j, v in enumerate(batch)]
    r = requests.post(
        "https://api.anthropic.com/v1/messages",
        headers={
            "Content-Type": "application/json",
            "x-api-key": ANTHROPIC_KEY,
            "anthropic-version": "2023-06-01"
        },
        json={
            "model": FILTER_MODEL,
            "max_tokens": 8000,
            "messages": [{"role": "user", "content": (
                PROMPT + f"Videos:\n{json.dumps(items)}\n"
                "Reply ONLY with JSON array like: [{\"i\":0,\"ok\":true}]. No other text."
            )}]
        },
        timeout=120
    )
    data = r.json()
    if not r.ok:
        raise RuntimeError(f"HTTP {r.status_code}: {data.get('error', {}).get('message', '')}")
    text = "".join(b.get("text", "") for b in data["content"] if b.get("type") == "text")
    results = json.loads(text[text.index("["):text.rindex("]") + 1])
    return {x["i"] for x in results if x.get("ok") is True}


def filter_with_claude(videos, previous):
    """Filter in batches. If a call fails, nothing new gets in unchecked: only
    made-for-kids channels and videos already on the site are kept."""
    previous_ids = {v["id"] for v in previous}
    approved, failed = [], 0
    for i in range(0, len(videos), 30):
        batch = videos[i:i+30]
        try:
            ok = ask_claude(batch)
            approved.extend(v for j, v in enumerate(batch) if j in ok)
        except Exception as e:
            failed += 1
            print(f"    claude error: {e}")
            approved.extend(v for v in batch
                            if v["id"] in previous_ids
                            or (not v.get("music") and v["channel"].strip() in KIDS_CHANNELS))
    if failed:
        print(f"::warning::AI filter failed on {failed} batch(es); unchecked videos were held back")
        have = {v["id"] for v in approved}
        approved.extend(v for v in previous if v["id"] not in have)
    return approved


def main():
    print(f"Fetching {len(set(CHANNEL_IDS))} channels + {len(POP_ARTISTS)} artists...")
    all_videos = []

    seen_channels = set()
    for cid in CHANNEL_IDS:
        if cid in seen_channels:
            continue
        seen_channels.add(cid)
        vids = fetch_channel_videos(cid)
        name = vids[0]["channel"] if vids else cid
        print(f"  {name}: {len(vids)} videos")
        all_videos.extend(vids)

    print("--- Specific songs ---")
    for song in SPECIFIC_SONGS:
        vids = fetch_artist_videos(song)
        print(f"  {song}: {len(vids)} videos")
        all_videos.extend(vids)

    print("--- Artists ---")
    for artist in POP_ARTISTS:
        vids = fetch_artist_videos(artist)
        print(f"  {artist}: {len(vids)} videos")
        all_videos.extend(vids)

    print(f"\nBefore filter: {len(all_videos)}")
    blocked = load_json("blocked.json", {})
    unique = {v["id"]: v for v in all_videos if v["id"] not in blocked}
    previous = [v for v in load_json("videos.json", {}).get("videos", [])
                if v["id"] not in blocked]
    filtered = filter_with_claude(list(unique.values()), previous)
    print(f"After filter: {len(filtered)}")

    music_count = sum(1 for v in filtered if v.get("music"))
    print(f"Music videos: {music_count}")

    with open("videos.json", "w") as f:
        json.dump({
            "updated": datetime.utcnow().isoformat() + "Z",
            "count": len(filtered),
            "videos": filtered
        }, f)

    print(f"Done. Saved {len(filtered)} videos.")


if __name__ == "__main__":
    main()
