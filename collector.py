import os
import asyncio
from datetime import datetime, timedelta, timezone
from telethon import TelegramClient
from telethon.tl.functions.messages import GetHistoryRequest
from dotenv import load_dotenv

load_dotenv()

API_ID = int(os.getenv("TG_API_ID", "0"))
API_HASH = os.getenv("TG_API_HASH", "")
PHONE = os.getenv("TG_PHONE", "")

# Fix for Python 3.14
try:
    loop = asyncio.get_event_loop()
except RuntimeError:
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)

client = TelegramClient("channel_monitor_session", API_ID, API_HASH, loop=loop)


async def collect_top_posts(channels: list, days: int = 7, top_n: int = 10) -> list:
    """
    Collect posts from all channels for the last N days.
    Sort by score (reactions + forwards + views*0.01).
    Return top_n posts.
    """
    since = datetime.now(timezone.utc) - timedelta(days=days)
    all_posts = []

    await client.start(phone=PHONE)

    for username in channels:
        try:
            posts = await fetch_channel_posts(username, since)
            all_posts.extend(posts)
        except Exception as e:
            print(f"Error fetching @{username}: {e}")
            continue

    # Sort by score descending
    all_posts.sort(key=lambda p: p["score"], reverse=True)
    return all_posts[:top_n]


async def fetch_channel_posts(username: str, since: datetime) -> list:
    """Fetch all posts from a channel since a given date."""
    entity = await client.get_entity(username)
    posts = []
    offset_id = 0
    limit = 100

    while True:
        history = await client(GetHistoryRequest(
            peer=entity,
            offset_id=offset_id,
            offset_date=None,
            add_offset=0,
            limit=limit,
            max_id=0,
            min_id=0,
            hash=0
        ))

        if not history.messages:
            break

        for msg in history.messages:
            if not msg.date:
                continue

            msg_date = msg.date
            if msg_date.tzinfo is None:
                msg_date = msg_date.replace(tzinfo=timezone.utc)

            if msg_date < since:
                return posts  # Older than our window, stop

            if not msg.message:
                continue  # Skip media-only posts with no text

            # Count reactions
            reactions = 0
            if msg.reactions and msg.reactions.results:
                reactions = sum(r.count for r in msg.reactions.results)

            views = msg.views or 0
            forwards = msg.forwards or 0

            # Score: reactions*10 + forwards*5 + views*0.01
            score = reactions * 10 + forwards * 5 + int(views * 0.01)

            posts.append({
                "channel": username,
                "text": msg.message or "",
                "reactions": reactions,
                "forwards": forwards,
                "views": views,
                "score": score,
                "date": msg_date.strftime("%d.%m.%Y %H:%M"),
                "url": f"https://t.me/{username}/{msg.id}",
                "msg_id": msg.id,
            })

        if len(history.messages) < limit:
            break

        offset_id = history.messages[-1].id

    return posts
