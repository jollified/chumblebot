import discord
from discord.ext import commands
import random
import asyncio
import re
import json
import os
from datetime import datetime
import pytz
from github import Github

# --- config ---
DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")
REPO_NAME = "jollified/roblox-changelogs"
FILE_PATH = "jihschangelogs.json"
COMMIT_MESSAGE = "chumblebot commit-patchJIHS"
WELCOME_CHANNEL_ID = 1392104805475942553

# --- setup ---
intents = discord.Intents.default()
intents.message_content = True
intents.members = True
bot = commands.Bot(command_prefix="!", intents=intents)

g = Github(GITHUB_TOKEN)
repo = g.get_repo(REPO_NAME)

statuslists = [
    ["jump in a hole simulator", "procrastichaos"],
    ["the devs lose their mind", "you.", "the numbers go up", "my life unraveling",
     "paint dry in 4K", "the devs run out of ideas", "lua tutorials", "oshi no ko"]
]


def discord_to_roblox(md_text):
    md_text = re.sub(r'\|\|(.*?)\|\|', r'\1', md_text)
    md_text = re.sub(r'<[@#&!][^>]+>', '', md_text)
    md_text = re.sub(r'https?://\S+', '', md_text)
    md_text = re.sub(r'\[.*$', '', md_text, flags=re.MULTILINE)
    md_text = re.sub(r'~~(.*?)~~', r'\1', md_text)
    md_text = re.sub(r'__(.*?)__', r'\1', md_text)
    md_text = re.sub(r'\*\*(.*?)\*\*', r'<b>\1</b>', md_text)
    md_text = re.sub(r'\*(.*?)\*', r'<i>\1</i>', md_text)
    md_text = re.sub(r'`(.*?)`', r'<font face="Code">\1</font>', md_text)

    def header_repl(match):
        level = len(match.group(1))
        text = match.group(2)
        size = max(28 * 2 - (level - 1) * 8, 12)
        return f'<font size="{size}">{text}</font>'

    md_text = re.sub(r'^(#{1,6})\s+(.*)$', header_repl, md_text, flags=re.MULTILINE)
    md_text = re.sub(r'^\s*\*\s+', '- ', md_text, flags=re.MULTILINE)

    return md_text


async def change_status():
    await bot.wait_until_ready()
    while not bot.is_closed():
        activitynum = random.randrange(0, len(statuslists))
        item = random.randrange(0, len(statuslists[activitynum]))
        activity_type = discord.ActivityType.playing if activitynum == 0 else discord.ActivityType.watching
        await bot.change_presence(
            activity=discord.Activity(type=activity_type, name=statuslists[activitynum][item]),
            status=discord.Status.dnd
        )
        await asyncio.sleep(60)


@bot.event
async def on_ready():
    print(f"Bot is online as {bot.user}")
    bot.loop.create_task(change_status())

@bot.event
async def on_message(message):
    if message.author == bot.user:
        return

    if "125424155918172" in message.content and (
        message.channel.id == 1436101342513987614 or
        message.channel.id == 1439866972052652132
    ):
        print("changelog detected, pushing to github...")
        richtext = discord_to_roblox(message.content)

        mdt = pytz.timezone("America/Edmonton")
        now = datetime.now(mdt)
        timestamp = now.strftime("%Y-%m-%d-%-I:%M%p MDT")
        richtext += f'\n\n<font size="17">{timestamp}</font>'

        new_patch = {"changelog": richtext}

        try:
            file = repo.get_contents(FILE_PATH)
            try:
                data = json.loads(file.decoded_content.decode())
                if "patches" not in data:
                    data["patches"] = []
            except json.JSONDecodeError:
                data = {"patches": []}

            data["patches"].append(new_patch)
            json_content = json.dumps(data, ensure_ascii=False, indent=2)
            repo.update_file(FILE_PATH, COMMIT_MESSAGE, json_content, file.sha)

        except Exception as e:
            # file doesn't exist yet, create it
            print(f"github fetch failed, attempting to create file: {e}")
            data = {"patches": [new_patch]}
            json_content = json.dumps(data, ensure_ascii=False, indent=2)
            repo.create_file(FILE_PATH, COMMIT_MESSAGE, json_content)

        await message.channel.send("✅")

    await bot.process_commands(message)

@bot.event
async def on_member_join(member):
    channel = bot.get_channel(WELCOME_CHANNEL_ID)
    if channel:
        await channel.send(f"welcome {member.mention}! 🤑")

@bot.event
async def on_member_remove(member):
    channel = bot.get_channel(WELCOME_CHANNEL_ID)
    if channel:
        await channel.send(f"{member.name} just left. 🥲")


@bot.command()
@commands.has_permissions(administrator=True)
async def purge(ctx):
    await ctx.channel.purge()

@bot.command()
@commands.has_permissions(ban_members=True)
async def ban(ctx, member: discord.Member, *, reason=None):
    if member == ctx.author:
        return await ctx.send("NO BLUDDY NO NO NO")
    if member == ctx.guild.me:
        return await ctx.send("NO!!! NO NO NO YOU'VE GOT IT ALL WRONG!!!!!!!")
    await ctx.guild.ban(member, reason=reason)
    await ctx.send(f"{member} has been banned")

@bot.command()
@commands.has_permissions(ban_members=True)
async def unban(ctx, user_id: int):
    bans = [entry async for entry in ctx.guild.bans()]
    for ban_entry in bans:
        if ban_entry.user.id == user_id:
            await ctx.guild.unban(ban_entry.user)
            return await ctx.send(f"Unbanned {ban_entry.user}!")
    await ctx.send("Couldn't find anyone banned under that user ID.")


bot.run(DISCORD_TOKEN)
