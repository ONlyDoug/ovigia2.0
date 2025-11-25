import discord
from discord.ext import commands
from discord import app_commands
import logging

class GuildManager(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.logger = logging.getLogger("GuildManager")

    @app_commands.command(name="add_tracked_guild", description="Adicionar guilda rastreada")
    @app_commands.checks.has_permissions(administrator=True)
    async def add_tracked_guild(self, interaction: discord.Interaction, albion_guild_id: str, guild_name: str, role: discord.Role, min_pve: int = 0, min_pvp: int = 0):
        await interaction.response.defer(ephemeral=True)

        try:
            query = """
                INSERT INTO tracked_guilds (server_id, albion_guild_id, albion_guild_name, discord_role_id, min_pve_fame, min_pvp_fame)
                VALUES ($1, $2, $3, $4, $5, $6)
                ON CONFLICT (server_id, albion_guild_id)
                DO UPDATE SET
                    albion_guild_name = EXCLUDED.albion_guild_name,
                    discord_role_id = EXCLUDED.discord_role_id,
                    min_pve_fame = EXCLUDED.min_pve_fame,
                    min_pvp_fame = EXCLUDED.min_pvp_fame;
            """
            await self.bot.pool.execute(query, interaction.guild.id, albion_guild_id, guild_name, role.id, min_pve, min_pvp)
            
            await interaction.followup.send(f"Guilda **{guild_name}** adicionada/atualizada com sucesso.", ephemeral=True)
            
        except Exception as e:
            self.logger.error(f"Error adding guild: {e}")
            await interaction.followup.send(f"Falha ao adicionar guilda: {e}", ephemeral=True)

    @app_commands.command(name="list_guilds", description="Listar todas as guildas rastreadas")
    @app_commands.checks.has_permissions(administrator=True)
    async def list_guilds(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        
        try:
            query = "SELECT * FROM tracked_guilds WHERE server_id = $1"
            guilds = await self.bot.pool.fetch(query, interaction.guild.id)
            
            if not guilds:
                await interaction.followup.send("Nenhuma guilda rastreada encontrada.", ephemeral=True)
                return

            embed = discord.Embed(title="Guildas Rastreadas", color=discord.Color.blue())
            for guild in guilds:
                role_id = guild['discord_role_id']
                role_mention = f"<@&{role_id}>" if role_id else "Nenhum"
                embed.add_field(
                    name=guild['albion_guild_name'],
                    value=f"ID: {guild['albion_guild_id']}\nCargo: {role_mention}\nMin PvE: {guild['min_pve_fame']}\nMin PvP: {guild['min_pvp_fame']}",
                    inline=False
                )
            
            await interaction.followup.send(embed=embed, ephemeral=True)

        except Exception as e:
            self.logger.error(f"Error listing guilds: {e}")
            await interaction.followup.send(f"Falha ao listar guildas: {e}", ephemeral=True)

    @app_commands.command(name="remove_guild", description="Remover uma guilda do rastreamento")
    @app_commands.checks.has_permissions(administrator=True)
    async def remove_guild(self, interaction: discord.Interaction, albion_guild_id: str):
        await interaction.response.defer(ephemeral=True)
        
        try:
            query = "DELETE FROM tracked_guilds WHERE server_id = $1 AND albion_guild_id = $2"
            result = await self.bot.pool.execute(query, interaction.guild.id, albion_guild_id)
            
            # Check if any row was deleted (result string format is usually "DELETE <count>")
            # But asyncpg execute returns status string.
            await interaction.followup.send(f"Guilda com ID {albion_guild_id} removida.", ephemeral=True)
        except Exception as e:
            self.logger.error(f"Error removing guild: {e}")
            await interaction.followup.send(f"Falha ao remover guilda: {e}", ephemeral=True)

async def setup(bot):
    await bot.add_cog(GuildManager(bot))
