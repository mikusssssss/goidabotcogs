import asyncio
from datetime import timedelta
import logging

import discord
from redbot.core import commands, Config

log = logging.getLogger("red.blunder")


class Blunder(commands.Cog):
    """Times out the author of a message that collects enough blunder reactions."""

    def __init__(self, bot):
        self.bot = bot
        self.config = Config.get_conf(self, identifier=2358983578)
        self.config.register_global(
            threshold=5,
            emoji_id=1580360406659108976,  # blunder emoji id rn i think pls dont change
            expire_time=120,  # in seconds
            timeout_time=15,  # in seconds
        )
        self.blundered_messages = []
        self.lock = asyncio.Lock()

    @commands.Cog.listener()
    async def on_raw_reaction_add(self, payload: discord.RawReactionActionEvent):
        if payload.guild_id is None:
            return

        config = await self.config.all()
        threshold = config["threshold"]
        emoji_id = config["emoji_id"]
        expire_time = config["expire_time"]
        timeout_time = config["timeout_time"]

        if payload.emoji.id != emoji_id:
            return

        if payload.message_id in self.blundered_messages:
            return

        guild = self.bot.get_guild(payload.guild_id)
        if guild is None:
            return

        channel = guild.get_channel_or_thread(payload.channel_id)
        if channel is None:
            return

        async with self.lock:
            if payload.message_id in self.blundered_messages:
                return

            try:
                message = await channel.fetch_message(payload.message_id)
            except (discord.NotFound, discord.Forbidden, discord.HTTPException):
                return

            age = (discord.utils.utcnow() - message.created_at).total_seconds()
            if age >= expire_time:
                return

            reaction = next(
                (
                    r
                    for r in message.reactions
                    if getattr(r.emoji, "id", None) == emoji_id
                ),
                None,
            )
            if reaction is None or reaction.count < threshold:
                return

            author = message.author
            if not isinstance(author, discord.Member):
                author = guild.get_member(author.id)
            if author is None:
                return

            self.blundered_messages.append(message.id)
            if len(self.blundered_messages) > 500:
                self.blundered_messages = self.blundered_messages[-250:]

        try:
            await author.timeout(timedelta(seconds=timeout_time), reason="BLUNDER!!!")
        except discord.Forbidden:
            log.warning(
                "Can't time out %s (%s): missing Moderate Members permission, "
                "or target's role is at/above the bot's, or target is admin/owner.",
                author,
                author.id,
            )
            return
        except discord.HTTPException:
            log.exception("Failed to time out %s (%s)", author, author.id)
            return

        try:
            await message.reply(
                f"BLUNDER!!! {author.display_name} has been timed out for {timeout_time}s.",
                mention_author=False,
            )
        except discord.HTTPException:
            pass

    @commands.group(name="blunder")
    @commands.is_owner()
    async def blunder(self, ctx):
        """Configure the blunder cog."""

    @blunder.command(name="setemojiid")
    async def setemoji(self, ctx, emoji_id: int):
        """Set the blunder emoji ID."""
        await self.config.emoji_id.set(emoji_id)
        await ctx.send(f"emoji_id updated to: {emoji_id}.")

    @blunder.command(name="setexpiretime")
    async def setexpiretime(self, ctx, expire_time: int):
        """Set how old (in seconds) a message can be and still get blundered."""
        await self.config.expire_time.set(expire_time)
        await ctx.send(f"expire time updated to: {expire_time}")

    @blunder.command(name="settimeout")
    async def settimeout(self, ctx, timeout_time: int):
        """Set the timeout length in seconds."""
        await self.config.timeout_time.set(timeout_time)
        await ctx.send(f"timeout time updated to: {timeout_time}")

    @blunder.command(name="setthreshold")
    async def setthreshold(self, ctx, threshold: int):
        """Set how many blunder reactions trigger the timeout."""
        await self.config.threshold.set(threshold)
        await ctx.send(f"threshold updated to: {threshold}")


async def setup(bot):
    await bot.add_cog(Blunder(bot))
