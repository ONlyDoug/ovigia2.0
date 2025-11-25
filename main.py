import discord
import os
import logging
from discord.ext import commands
from dotenv import load_dotenv
from supabase import create_client, Client

# Setup Logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("AlbionSentinel")

# Load Environment Variables
load_dotenv()
DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

if not DISCORD_TOKEN:
    logger.critical("DISCORD_TOKEN not found!")
    exit(1)
if not SUPABASE_URL or not SUPABASE_KEY:
    logger.critical("Supabase credentials not found!")
    exit(1)

# Initialize Supabase
try:
    supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)
    logger.info("Connected to Supabase.")
except Exception as e:
    logger.critical(f"Failed to connect to Supabase: {e}")
    exit(1)

# Initialize Bot
intents = discord.Intents.default()
intents.members = True
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)

# Make supabase accessible to cogs
bot.supabase = supabase

@bot.event
async def on_ready():
    logger.info(f"Logged in as {bot.user} (ID: {bot.user.id})")
    logger.info("------")
    
    # Load Cogs
    initial_extensions = [
        "cogs.structure_builder",
        "cogs.registration",
        "cogs.guild_manager"
    ]

    for extension in initial_extensions:
        try:
            bot.load_extension(extension)
            logger.info(f"Loaded extension: {extension}")
        except Exception as e:
            logger.error(f"Failed to load extension {extension}: {e}")

    # Sync commands
    try:
        await bot.sync_commands()
        logger.info("Commands synced.")
    except Exception as e:
        logger.error(f"Failed to sync commands: {e}")

if __name__ == "__main__":
    bot.run(DISCORD_TOKEN)
