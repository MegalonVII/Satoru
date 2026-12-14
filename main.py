import discord
import logging

from discord.ext import commands
from os import getenv
from dotenv import load_dotenv
from datetime import datetime

from utils import *

# token instantiation
load_dotenv()
TOKEN=getenv('DISCORD_TOKEN')

# bot initialization
bot=commands.Bot(command_prefix = '.gojo ', intents=discord.Intents.all())
bot.remove_command('help')
extensions=['fun', 'economy', 'admin', 'misc', 'birthday', 'music', 'events']

HELP_TITLES = {
    "home": "Need help?",
    "fun": "Fun Commands",
    "economy": "Economical Commands",
    "admin": "Administrative Commands",
    "birthday": "Birthday Commands",
    "music": "Musical Commands",
    "misc": "Miscellaneous Commands",
}

HELP_DATA = load_help()

# bot forced to use in server
@bot.check
async def cog_check(ctx):
    return bool(ctx.guild)

# bot help command
@bot.command(name='help')
async def help(ctx, page: str = "home"):
    page = page.lower()

    if page not in HELP_DATA:
        options = ", ".join(f"`{key}`" for key in HELP_DATA.keys() if key != "home")
        return await error(ctx, f'Invalid page name. Try one of: {options}')

    embed = discord.Embed(color=EMBED_COLOR)
    embed.title = HELP_TITLES.get(page, f"{page.capitalize()} Commands")

    commands_list = HELP_DATA[page]["commands"]
    descriptions_list = HELP_DATA[page]["descriptions"]

    for name, value in zip(commands_list, descriptions_list):
        embed.add_field(name=name, value=value, inline=False)

    if page != "home":
        embed.set_footer(text=f'Viewing page: {page}')
    
    embed.set_thumbnail(url=bot.user.avatar.url)
    return await ctx.reply(embed=embed, mention_author=False)

# on_ready
@bot.event
async def on_ready():
    for file in files: # creates all lists wom stores
        create_list(file)
    create_birthday_list()

    guild = bot.guilds[0] # strip
    if str(guild.id) not in lists["channel"]:
        set_list_entry("channel", guild.id, guild.text_channels[0].id)
      
    for extension in extensions: # loads extensions once, including after reconnects
        extension_name = f'exts.{extension}'
        if extension_name not in bot.extensions:
            await bot.load_extension(extension_name)

    for member in bot.guilds[0].members:
        if not member.bot:
            id_str = str(member.id)
            id = member.id
            if not id_str in lists["coins"].keys():
                add_coins(id, 100)
            if not id_str in lists["bank"].keys():
                direct_to_bank(id, 0)
            if id_str not in lists["tts"].keys():
                set_list_entry("tts", id, False)

    __import__("utils").starttime = datetime.now(timezone(login_timezone))
    discord.opus.load_opus('/opt/homebrew/lib/libopus.0.dylib')

    return print(f"Logged in as: {bot.user.name}\nID: {bot.user.id}\n" + get_login_time(login_timezone)) # fully logged in with everything loaded in the backend

# everything has finally been set up
# we can now run the bot
async def main():
    await bot.start(TOKEN)

try:
    asyncio.run(main())
except KeyboardInterrupt:
    pass
