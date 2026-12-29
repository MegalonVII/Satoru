import discord
import pandas as pd
import asyncio

from discord.ext import commands, tasks
from pytz import timezone
from datetime import datetime
from random import choice

from utils import *

# bot events start here
# on_message, on_command_error, on_message_delete, on_message_edit, on_member_join, on_member_update, on_member_ban, on_member_remove, wish_birthday
class Events(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.information = ["messages", "reply_choices", "reactions"]
        
        for item in self.information:
            setattr(self, item, load_info(item))

        self._new_year_sent = set()

        # loops
        self.wish_birthday.start()
        self.wish_new_year.start()

    @commands.Cog.listener()
    async def on_message(self, message):
        if not message.guild or message.author.bot:
            return

        await MessageHandlers.passive_tts(message, self.bot)
        await MessageHandlers.custom_commands(message, lists)
        await MessageHandlers.phrase_triggers(message)
        await MessageHandlers.ping_responses(message, self.bot.user, self.reply_choices, self.reactions)

    @commands.Cog.listener()
    async def on_command_error(self, ctx, exc):
        if not ctx.message.content.split()[1] in list(lists["commands"].keys()):
            return await error(ctx, f'Try ".gojo help" ({exc})')

    @commands.Cog.listener()
    async def on_message_delete(self, message):
        if message.author.bot or (message.content and message.content.startswith('.gojo ')):
            return

        channel = message.channel.id
        message_id = message.id
        snipe_data[channel] = {
            "content": str(message.content) if message.content else "",
            "author": message.author,
            "id": message_id,
            "attachment": message.attachments[0] if message.attachments else None
        }

        async def cleanup_snipe():
            await asyncio.sleep(60)
            if snipe_data.get(channel) and snipe_data[channel]["id"] == message_id:
                del snipe_data[channel]
        
        self.bot.loop.create_task(cleanup_snipe())

    @commands.Cog.listener()
    async def on_message_edit(self, message_before, message_after):
        if message_after.author.bot:
            return

        channel = message_after.channel.id
        message_id = message_after.id
        editsnipe_data[channel] = {
            "content": str(message_before.content) if message_before.content else "",
            "author": message_after.author,
            "id": message_id
        }

        async def cleanup_editsnipe():
            await asyncio.sleep(60)
            if editsnipe_data.get(channel) and editsnipe_data[channel]["id"] == message_id:
                del editsnipe_data[channel]
        
        self.bot.loop.create_task(cleanup_editsnipe())

    @commands.Cog.listener()
    async def on_member_join(self, member):
        if not member.bot:
            if str(member.id) not in lists["tts"]:
                set_list_entry("tts", member.id, False)
            try:
                peep_role = discord.utils.get(member.guild.roles, name="Peep")
                await member.add_roles(peep_role)
            except:
                pass
            add_coins(member.id,100)
            direct_to_bank(member.id, 0)
            return await member.guild.system_channel.send(f"Welcome, {member.mention}, to **Chan's Strip**! This is your one-way ticket to pleasure never felt before. You'll NEVER want to leave from here...\nFor a grasp of the rules, however (yes, we have those), we do ask that you check <#1512218538470015056>.\n*Remember to take breaks. Dying to win and risking death to win are completely different.*")
        else:
            try:
                beep = discord.utils.get(member.guild.roles, name="beep")
                return await member.add_roles(beep)
            except:
                pass
    
    @commands.Cog.listener()
    async def on_member_update(self, before, after):
        if after.is_timed_out() == True and before.is_timed_out() == False:
            return await before.guild.system_channel.send(f"{after.mention} got muted. They probably deserved it. <:bye:1512544361101918359>")
          
        if after.is_timed_out() == False and before.is_timed_out() == True:
            return await before.guild.system_channel.send(f"Welcome back, {after.mention}. Don\'t do that again, loser. <:agony:1512243924515819691>")
    
    @commands.Cog.listener()
    async def on_member_ban(self, guild, user):
        return await guild.system_channel.send(f"{user.name} has been banned! Rest in piss, bitch. <:useless:1512244209992728717>")
    
    @commands.Cog.listener()
    async def on_member_remove(self, member):
        lists_to_check = [name for name in files if name not in {"commands", "channel"}]
        for name in lists_to_check:
            try:
                csv = pd.read_csv(f'csv/{name}.csv')
            except pd.errors.EmptyDataError:
                continue
            csv = csv[csv['user_id'] != member.id]
            csv.to_csv(f'csv/{name}.csv', index=False)
            create_list(name)
        try:
            csv = pd.read_csv('csv/birthdays.csv')
        except pd.errors.EmptyDataError:
            user_info.pop(member.id, None)
            return
        csv = csv[csv['user_id'] != member.id]
        csv.to_csv('csv/birthdays.csv', index=False)
        user_info.pop(member.id, None)
        create_birthday_list()

    @tasks.loop(seconds=1)
    async def wish_birthday(self):
        strip = self.bot.guilds[0]
        role = discord.utils.get(strip.roles, name="Birthday!")

        for key in user_info.keys():
            time_person = datetime.now(timezone(user_info[key]['timezone']))
            time_person_date = time_person.strftime('%m-%d')
            time_person_exact = [int(time_person.strftime('%H')), int(time_person.strftime('%M')), int(time_person.strftime('%S'))]

            if time_person_date == user_info[key]['birthdate'] and time_person_exact == [0,0,0]:
                member = strip.get_member(int(key))
                if member:
                    await strip.system_channel.send(
                        content=f'❤️ 🎉 Happy Birthday, <@{member.id}>! {choice(self.messages)} 🎂 ❤️',
                        file=discord.File("img/mario-birthday.gif")
                    )

                    if role and role not in member.roles:
                        await member.add_roles(role, reason=f"it is {member.name}'s birthday")

                        async def remove_role_later(m, r):
                            try:
                                await asyncio.sleep(86400)  # 24h in seconds
                                if r in m.roles:
                                    await m.remove_roles(r, reason=f"it is no longer {m.name}'s birthday")
                            except asyncio.CancelledError:
                                pass

                        self.bot.loop.create_task(remove_role_later(member, role))

    @tasks.loop(seconds=1)
    async def wish_new_year(self):
        strip = self.bot.guilds[0]
        timezone_groups = {}

        for user_id in user_info.keys():
            user_id = int(user_id)
            if user_id == self.bot.user.id:
                continue

            timezone_name = user_info[user_id].get('timezone')
            local_now = datetime.now(timezone(timezone_name))
            if local_now.strftime('%m-%d %H:%M') != '01-01 00:00':
                continue

            member = strip.get_member(user_id)
            if member.bot:
                continue

            year_key = (timezone_name, local_now.year)
            if year_key in self._new_year_sent:
                continue
            timezone_groups.setdefault(year_key, []).append(member.mention)

        for (timezone_name, year), mentions in timezone_groups.items():
            self._new_year_sent.add((timezone_name, year))
            await strip.system_channel.send(content=f'{" ".join(mentions)}\n# 🎉 Happy New Year! 🎉')

    @wish_birthday.before_loop
    @wish_new_year.before_loop
    async def before_looping(self):
        await self.bot.wait_until_ready()

    def cog_unload(self):
        self.wish_birthday.cancel()
        self.wish_new_year.cancel()
        if hasattr(self, '_role_removal_tasks'):
            for task in self._role_removal_tasks:
                if not task.done():
                    task.cancel()


async def setup(bot):
    await bot.add_cog(Events(bot))
