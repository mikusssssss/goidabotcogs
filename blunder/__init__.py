from .blunder import Blunder

async def setup(bot):
    await bot.add_cog(Blunder(bot))
