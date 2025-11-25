import discord
import os
import logging
import asyncpg
from discord.ext import commands
from dotenv import load_dotenv

# Setup Logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("AlbionSentinel")

# Load Environment Variables
load_dotenv()
DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
DATABASE_URL = os.getenv("DATABASE_URL")

if not DISCORD_TOKEN:
    logger.critical("DISCORD_TOKEN not found!")
    exit(1)
if not DATABASE_URL:
    logger.critical("DATABASE_URL not found!")
    exit(1)

# Initialize Bot
intents = discord.Intents.default()
intents.members = True
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)

@bot.event
async def on_ready():
    logger.info(f"Logged in as {bot.user} (ID: {bot.user.id})")
    logger.info("------")
    
    # Initialize Database Pool
    try:
        bot.pool = await asyncpg.create_pool(dsn=DATABASE_URL)
        logger.info("Connected to PostgreSQL (Supabase Transaction Pooler).")
    except Exception as e:
        logger.critical(f"Failed to connect to Database: {e}")
        exit(1)
    
    # Load Cogs
    initial_extensions = [
        "cogs.structure_builder",
        "cogs.registration",
        "cogs.guild_manager"
    ]

    for extension in initial_extensions:
        try:
            await bot.load_extension(extension)
            logger.info(f"Loaded extension: {extension}")
        except Exception as e:
            logger.error(f"Failed to load extension {extension}: {e}")

    # Sync commands
    try:
        await bot.tree.sync()
        logger.info("Commands synced.")
    except Exception as e:
        logger.error(f"Failed to sync commands: {e}")

if __name__ == "__main__":
    bot.run(DISCORD_TOKEN)
