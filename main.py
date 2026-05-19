"""
Discord Moderation Bot - Auto-mod, logging, warnings, mute, ban.
Uses discord.py with slash commands.
"""

import os
import json
import discord
from discord import app_commands
from discord.ext import commands
from datetime import datetime, timedelta

# ─────────────────────────────────────────────────────────────────────────────
#  CONFIG
# ─────────────────────────────────────────────────────────────────────────────
CONFIG_FILE = "config.json"
WARNINGS_FILE = "warnings.json"

def load_config():
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "r") as f:
            return json.load(f)
    return {"token": "", "prefix": "!", "log_channel": None, "mute_role": None}

def load_warnings():
    if os.path.exists(WARNINGS_FILE):
        with open(WARNINGS_FILE, "r") as f:
            return json.load(f)
    return {}

def save_warnings(data):
    with open(WARNINGS_FILE, "w") as f:
        json.dump(data, f, indent=2)

config = load_config()
warnings_data = load_warnings()

# ─────────────────────────────────────────────────────────────────────────────
#  BOT SETUP
# ─────────────────────────────────────────────────────────────────────────────
intents = discord.Intents.default()
intents.message_content = True
intents.members = True

bot = commands.Bot(command_prefix=config.get("prefix", "!"), intents=intents)

# ─────────────────────────────────────────────────────────────────────────────
#  EVENTS
# ─────────────────────────────────────────────────────────────────────────────
@bot.event
async def on_ready():
    print(f"[+] Logged in as {bot.user} ({bot.user.id})")
    print(f"[+] Servers: {len(bot.guilds)}")
    try:
        synced = await bot.tree.sync()
        print(f"[+] Synced {len(synced)} slash commands")
    except Exception as e:
        print(f"[-] Sync failed: {e}")

@bot.event
async def on_message(message):
    if message.author.bot:
        return

    # Auto-mod: check for banned words
    banned_words = config.get("banned_words", [])
    if any(word.lower() in message.content.lower() for word in banned_words):
        await message.delete()
        await message.channel.send(f"{message.author.mention} watch your language.", delete_after=5)
        await log_action(message.guild, f"Auto-deleted message from {message.author} | Banned word detected")

    await bot.process_commands(message)

@bot.event
async def on_member_join(member):
    await log_action(member.guild, f"Member joined: {member} ({member.id})")

@bot.event
async def on_member_remove(member):
    await log_action(member.guild, f"Member left: {member} ({member.id})")

# ─────────────────────────────────────────────────────────────────────────────
#  LOGGING
# ─────────────────────────────────────────────────────────────────────────────
async def log_action(guild, message):
    log_channel_id = config.get("log_channel")
    if log_channel_id:
        channel = guild.get_channel(int(log_channel_id))
        if channel:
            embed = discord.Embed(description=message, color=0x5865F2, timestamp=datetime.utcnow())
            await channel.send(embed=embed)

# ─────────────────────────────────────────────────────────────────────────────
#  COMMANDS
# ─────────────────────────────────────────────────────────────────────────────
@bot.tree.command(name="warn", description="Warn a user")
@app_commands.checks.has_permissions(manage_messages=True)
async def warn(interaction: discord.Interaction, member: discord.Member, reason: str = "No reason"):
    guild_id = str(interaction.guild.id)
    user_id = str(member.id)

    if guild_id not in warnings_data:
        warnings_data[guild_id] = {}
    if user_id not in warnings_data[guild_id]:
        warnings_data[guild_id][user_id] = []

    warnings_data[guild_id][user_id].append({
        "reason": reason,
        "moderator": str(interaction.user.id),
        "date": datetime.utcnow().isoformat()
    })
    save_warnings(warnings_data)

    count = len(warnings_data[guild_id][user_id])
    await interaction.response.send_message(f"Warned {member.mention} | Reason: {reason} | Total warnings: {count}")
    await log_action(interaction.guild, f"Warn: {member} by {interaction.user} | {reason} (#{count})")

@bot.tree.command(name="warnings", description="Check warnings for a user")
async def check_warnings(interaction: discord.Interaction, member: discord.Member):
    guild_id = str(interaction.guild.id)
    user_id = str(member.id)

    warns = warnings_data.get(guild_id, {}).get(user_id, [])
    if not warns:
        await interaction.response.send_message(f"{member.mention} has no warnings.")
        return

    embed = discord.Embed(title=f"Warnings for {member}", color=0xFF0000)
    for i, w in enumerate(warns[-10:], 1):
        embed.add_field(name=f"#{i} - {w['date'][:10]}", value=w["reason"], inline=False)
    embed.set_footer(text=f"Total: {len(warns)}")
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="kick", description="Kick a member")
@app_commands.checks.has_permissions(kick_members=True)
async def kick(interaction: discord.Interaction, member: discord.Member, reason: str = "No reason"):
    await member.kick(reason=reason)
    await interaction.response.send_message(f"Kicked {member.mention} | {reason}")
    await log_action(interaction.guild, f"Kick: {member} by {interaction.user} | {reason}")

@bot.tree.command(name="ban", description="Ban a member")
@app_commands.checks.has_permissions(ban_members=True)
async def ban(interaction: discord.Interaction, member: discord.Member, reason: str = "No reason"):
    await member.ban(reason=reason)
    await interaction.response.send_message(f"Banned {member.mention} | {reason}")
    await log_action(interaction.guild, f"Ban: {member} by {interaction.user} | {reason}")

@bot.tree.command(name="mute", description="Timeout a member")
@app_commands.checks.has_permissions(moderate_members=True)
async def mute(interaction: discord.Interaction, member: discord.Member, minutes: int = 10, reason: str = "No reason"):
    duration = timedelta(minutes=minutes)
    await member.timeout(duration, reason=reason)
    await interaction.response.send_message(f"Muted {member.mention} for {minutes}m | {reason}")
    await log_action(interaction.guild, f"Mute: {member} for {minutes}m by {interaction.user} | {reason}")

@bot.tree.command(name="unmute", description="Remove timeout from a member")
@app_commands.checks.has_permissions(moderate_members=True)
async def unmute(interaction: discord.Interaction, member: discord.Member):
    await member.timeout(None)
    await interaction.response.send_message(f"Unmuted {member.mention}")
    await log_action(interaction.guild, f"Unmute: {member} by {interaction.user}")

@bot.tree.command(name="purge", description="Delete messages")
@app_commands.checks.has_permissions(manage_messages=True)
async def purge(interaction: discord.Interaction, amount: int = 10):
    await interaction.response.defer(ephemeral=True)
    deleted = await interaction.channel.purge(limit=amount)
    await interaction.followup.send(f"Deleted {len(deleted)} messages.", ephemeral=True)
    await log_action(interaction.guild, f"Purge: {len(deleted)} messages by {interaction.user} in #{interaction.channel}")

@bot.tree.command(name="setlog", description="Set the log channel")
@app_commands.checks.has_permissions(administrator=True)
async def setlog(interaction: discord.Interaction, channel: discord.TextChannel):
    config["log_channel"] = str(channel.id)
    with open(CONFIG_FILE, "w") as f:
        json.dump(config, f, indent=2)
    await interaction.response.send_message(f"Log channel set to {channel.mention}")

# ─────────────────────────────────────────────────────────────────────────────
#  RUN
# ─────────────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    token = config.get("token", "")
    if not token:
        token = input("Enter bot token: ").strip()
        config["token"] = token
        with open(CONFIG_FILE, "w") as f:
            json.dump(config, f, indent=2)

    bot.run(token)
