import discord
from discord.ext import tasks
from discord import app_commands
from devotionals import DEVOTIONALS
from dotenv import load_dotenv
import os
import asyncio
from datetime import datetime, timedelta
import pytz

# -------------------- CONFIGURE --------------------
load_dotenv()
TOKEN = os.getenv("DISCORD_TOKEN")  # Bot token from .env
CHANNEL_ID = 1459954102107898111   # Your fixed channel ID
INDEX_FILE = "index.txt"           # Tracks which devotional is next
# ---------------------------------------------------

# Set up client and command tree (no privileged intents needed)
intents = discord.Intents.default()  # Only default intents
client = discord.Client(intents=intents)
tree = app_commands.CommandTree(client)

# -------------------- Helper Functions --------------------

# Get the next devotional index
def get_next_index():
    if not os.path.exists(INDEX_FILE):
        with open(INDEX_FILE, "w") as f:
            f.write("0")
        return 0
    with open(INDEX_FILE, "r") as f:
        idx = int(f.read())
    return idx

# Update the index
def update_index(idx):
    with open(INDEX_FILE, "w") as f:
        f.write(str(idx))

# Send devotional
async def send_devotional_now():
    channel = client.get_channel(CHANNEL_ID)
    if channel is None:
        print("Channel not found. Check your CHANNEL_ID.")
        return

    idx = get_next_index()
    devotional = DEVOTIONALS[idx]

    embed = discord.Embed(
        title=devotional["title"],
        description=f"{devotional['scripture']}\n\n{devotional['body']}",
        color=discord.Color.gold()
    )

    embed.add_field(name="🙏 Prayer", value=devotional["prayer"], inline=False)
    embed.add_field(name="❓ Reflection Question", value=devotional["question"], inline=False)

    await channel.send(embed=embed)

    next_idx = (idx + 1) % len(DEVOTIONALS)
    update_index(next_idx)

# Calculate seconds until next 9 AM CST
def seconds_until_9am_cst():
    tz = pytz.timezone("US/Central")
    now = datetime.now(tz)
    next_9am = now.replace(hour=9, minute=0, second=0, microsecond=0)
    if now >= next_9am:
        next_9am += timedelta(days=1)
    return (next_9am - now).total_seconds()

# Daily loop to post at 9 AM CST
async def daily_devotional_loop():
    await client.wait_until_ready()
    while not client.is_closed():
        wait_seconds = seconds_until_9am_cst()
        print(f"Waiting {wait_seconds/3600:.2f} hours until next devotional.")
        await asyncio.sleep(wait_seconds)
        await send_devotional_now()

# -------------------- Slash Command for Test --------------------
@tree.command(name="testdev", description="Send a test devotional immediately")
async def testdev(interaction: discord.Interaction):
    idx = get_next_index()
    devotional = DEVOTIONALS[idx]

    embed = discord.Embed(
        title=devotional["title"],
        description=f"{devotional['scripture']}\n\n{devotional['body']}",
        color=discord.Color.gold()
    )
    embed.add_field(name="🙏 Prayer", value=devotional["prayer"], inline=False)
    embed.add_field(name="❓ Reflection Question", value=devotional["question"], inline=False)

    await interaction.response.send_message(embed=embed)

# -------------------- Bot Events --------------------
@client.event
async def on_ready():
    await tree.sync()
    print(f"{client.user} is connected and commands synced!")
    client.loop.create_task(daily_devotional_loop())

# -------------------- Run Bot --------------------
client.run(TOKEN)
