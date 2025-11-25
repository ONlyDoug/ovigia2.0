import discord
from discord.ext import commands
from discord import app_commands
import logging

class GuildManager(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.logger = logging.getLogger("GuildManager")

    @app_commands.command(name="add_guild", description="Adicionar uma guilda à lista de rastreamento")
    @app_commands.checks.has_permissions(administrator=True)
    async def add_guild(self, interaction: discord.Interaction, albion_guild_id: str, role: discord.Role, min_pve: int = 0, min_pvp: int = 0):
        """
        Adds a guild to the tracking list with associated role and fame requirements.
        """
        await interaction.response.defer(ephemeral=True)
        
        try:
            # We need the guild name, but for now we'll use a placeholder or fetch it if we had an API for it.
            # Since we only have player API in the prompt, we will assume the user provides the ID correctly 
            # and we might fetch the name later or ask for it. 
            # For simplicity, let's assume we can't easily get the name without a player from that guild, 
            # so we might want to ask for the name as well, but the prompt said "CRUD simple".
            # Let's just use the ID as the name for now or add a parameter.
            # Actually, looking at the schema: albion_guild_name is required.
            # I'll add it as a parameter.
            pass
        except Exception as e:
            self.logger.error(f"Error in add_guild: {e}")
            await interaction.followup.send(f"Ocorreu um erro: {e}", ephemeral=True)

    # Re-implementing with guild_name parameter
    @app_commands.command(name="add_tracked_guild", description="Adicionar guilda rastreada")
    @app_commands.checks.has_permissions(administrator=True)
    async def add_tracked_guild(self, interaction: discord.Interaction, albion_guild_id: str, guild_name: str, role: discord.Role, min_pve: int = 0, min_pvp: int = 0):
        await interaction.response.defer(ephemeral=True)

        try:
            data = {
                "server_id": interaction.guild.id,
                "albion_guild_id": albion_guild_id,
                "albion_guild_name": guild_name,
                "discord_role_id": role.id,
                "min_pve_fame": min_pve,
                "min_pvp_fame": min_pvp
            }

            self.bot.supabase.table("tracked_guilds").upsert(data).execute()
            await interaction.followup.send(f"Guilda **{guild_name}** adicionada/atualizada com sucesso.", ephemeral=True)
            
        except Exception as e:
            self.logger.error(f"Error adding guild: {e}")
            await interaction.followup.send(f"Falha ao adicionar guilda: {e}", ephemeral=True)

    @app_commands.command(name="list_guilds", description="Listar todas as guildas rastreadas")
    @app_commands.checks.has_permissions(administrator=True)
    async def list_guilds(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        
        try:
            response = self.bot.supabase.table("tracked_guilds").select("*").eq("server_id", interaction.guild.id).execute()
            guilds = response.data
            
            if not guilds:
                await interaction.followup.send("Nenhuma guilda rastreada encontrada.", ephemeral=True)
                return

            embed = discord.Embed(title="Guildas Rastreadas", color=discord.Color.blue())
            for guild in guilds:
                role_mention = f"<@&{guild['discord_role_id']}>" if guild['discord_role_id'] else "Nenhum"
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
            self.bot.supabase.table("tracked_guilds").delete().eq("server_id", interaction.guild.id).eq("albion_guild_id", albion_guild_id).execute()
            await interaction.followup.send(f"Guilda com ID {albion_guild_id} removida.", ephemeral=True)
        except Exception as e:
            self.logger.error(f"Error removing guild: {e}")
            await interaction.followup.send(f"Falha ao remover guilda: {e}", ephemeral=True)

async def setup(bot):
    await bot.add_cog(GuildManager(bot))
