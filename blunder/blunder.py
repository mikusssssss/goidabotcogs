from redbot.core import commands, Config
from datetime import datetime, timedelta
import discord

class Blunder(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.config = Config.get_conf(self, identifier=2358983578)
        self.config.register_global(
            threshold=5,
            emoji_id=1580360406659108976, #blunder emoji id rn i think pls dont change,
            expire_time=120, #in seconds
            timeout_time = 15
        )
        self.blundered_messages = []
    
    @commands.Cog.listener()
    async def on_raw_reaction_add(self, payload: discord.RawReactionActionEvent):
        config = await self.config.all()
        threshold = config["threshold"]
        emoji_id = config["emoji_id"]
        expire_time = config["expire_time"]

        guild = self.bot.get_guild(payload.guild_id)
        if guild is None:
            return

        if(payload.emoji.id != emoji_id):
            return

        channel = self.bot.get_channel(payload.channel_id)
        if not channel:
            return

        message = await channel.fetch_message(payload.message_id)
        if not message:
            return
        if message.id in self.blundered_messages:
            return
        
        if((discord.utils.utcnow() - message.created_at).total_seconds() >= expire_time):
            return

        reaction = discord.utils.get(message.reactions, emoji=payload.emoji)
        if not reaction or reaction.count < threshold:
            return
        
        author = guild.get_member(payload.message_author_id)
        if (author is None):
            return

        timeout_time = config["timeout_time"]
        self.blundered_messages.append(message.id)
        try:
            await author.timeout(timedelta(seconds=timeout_time), reason="BLUNDER!!!")
        except discord.Forbidden:
            pass
        
    @commands.group(name="blunder")
    @commands.is_owner()
    async def blunder(self, ctx):
        pass

    @blunder.command(name="setemojiid")
    @commands.is_owner()
    async def setemoji(self, ctx, emoji_id: int):
        await self.config.emoji_id.set(emoji_id)
        await ctx.send(f"emoji_id updated to: {emoji_id}.")
    
    @blunder.command(name="setexpiretime")
    @commands.is_owner()
    async def setexpiretime(self, ctx, expire_time: int):
        await self.config.expire_time.set(expire_time)
        await ctx.send(f"expire time updated to: {expire_time}")

    @blunder.command(name="settimeout")
    @commands.is_owner()
    async def settimeout(self, ctx, timeout_time: int):
        await self.config.timeout_time.set(timeout_time)
        await ctx.send(f"timeout time updated to: {timeout_time}")

    async def setup(bot):
        await bot.add_cog(Blunder(bot))


    