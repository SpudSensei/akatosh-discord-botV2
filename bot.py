import discord
from discord.ext import commands
from discord import app_commands
from google import genai # NEW: Import the Google GenAI SDK
import os
from dotenv import load_dotenv
from datetime import datetime 

# --- Load environment variables ---
load_dotenv()
DISCORD_TOKEN = os.getenv("DISCORD_TOKEN") 
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY") # Load Gemini Key

# --- Setup Gemini Client ---
gemini_client = genai.Client(api_key=GEMINI_API_KEY)
GEMINI_MODEL = "gemini-3.5-flash"

# --- Discord Bot Setup ---
intents = discord.Intents.default()
intents.message_content = True
intents.members = True
intents.guilds = True
intents.voice_states = True
bot = commands.Bot(command_prefix="!", intents=intents)

@bot.event
async def on_ready():
    await bot.tree.sync()
    print(f"✅ Logged in as {bot.user} and slash commands synced.")

# --- Slash Command: /ask ---
@bot.tree.command(name="ask", description="Ask Akatosh a question.")
@app_commands.describe(question="What do you want to ask Akatosh?")
async def ask(interaction: discord.Interaction, question: str):
    await interaction.response.defer(thinking=True)

    try:
        # We use client.aio to run it asynchronously so it doesn't freeze the bot!
        response = await gemini_client.aio.models.generate_content(
            model=GEMINI_MODEL,
            contents=question
        )
        reply = response.text.strip()
        
        # Discord has a 2000 character limit per message. 
        if len(reply) > 2000:
            reply = reply[:1996] + "..."
            
        await interaction.followup.send(reply)
    except Exception as e:
        await interaction.followup.send(f"⚠️ Error: {str(e)}")

# --- Server Log System ---
LOG_CHANNEL_NAME = "bot-log"  # Can be changed to desired log channel name in server

async def get_log_channel(guild: discord.Guild):
    return discord.utils.get(guild.text_channels, name=LOG_CHANNEL_NAME)

# Get current timestamp
def get_current_time():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

@bot.event
async def on_member_join(member):
    channel = await get_log_channel(member.guild)
    if channel:
        timestamp = get_current_time()
        await channel.send(f"**[{timestamp}]** 📥 **{member}** joined the server.")

@bot.event
async def on_member_remove(member):
    channel = await get_log_channel(member.guild)
    if channel:
        timestamp = get_current_time()
        await channel.send(f"**[{timestamp}]** 📤 **{member}** left the server.")

@bot.event
async def on_message_delete(message):
    if message.author.bot:
        return
    channel = await get_log_channel(message.guild)
    if channel:
        timestamp = get_current_time()
        await channel.send(f"**[{timestamp}]** 🗑️ **Message Deleted** by {message.author}: `{message.content}`")

@bot.event
async def on_message_edit(before, after):
    if before.author.bot or before.content == after.content:
        return
    channel = await get_log_channel(before.guild)
    if channel:
        timestamp = get_current_time()
        await channel.send(
            f"**[{timestamp}]** ✏️ **Message Edited** by {before.author}:\n"
            f"Before: `{before.content}`\nAfter: `{after.content}`"
        )

@bot.event
async def on_voice_state_update(member, before, after):
    channel = await get_log_channel(member.guild)
    if channel:
        timestamp = get_current_time()
        if not before.channel and after.channel:
            await channel.send(f"**[{timestamp}]** 🔊 **{member}** joined voice channel: `{after.channel.name}`")
        elif before.channel and not after.channel:
            await channel.send(f"**[{timestamp}]** 🔇 **{member}** left voice channel: `{before.channel.name}`")
        elif before.channel != after.channel:
            await channel.send(
                f"**[{timestamp}]** 🔄 **{member}** switched from `{before.channel.name}` to `{after.channel.name}`"
            )

# --- Run Bot ---
bot.run(DISCORD_TOKEN)
