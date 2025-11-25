import discord
from discord.ext import commands
from discord import app_commands
import logging

class StructureBuilder(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.logger = logging.getLogger("StructureBuilder")

    @app_commands.command(name="setup_structure", description="Constrói as categorias e canais necessários")
    @app_commands.checks.has_permissions(administrator=True)
    async def setup_structure(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        guild = interaction.guild

        try:
            # 1. Create Categories
            # Recruitment Category
            cat_recruitment = discord.utils.get(guild.categories, name="📋｜RECRUTAMENTO")
            if not cat_recruitment:
                cat_recruitment = await guild.create_category("📋｜RECRUTAMENTO")
            
            # Applications Category (Private)
            cat_applications = discord.utils.get(guild.categories, name="🎫｜APLICAÇÕES")
            if not cat_applications:
                overwrites = {
                    guild.default_role: discord.PermissionOverwrite(read_messages=False),
                    guild.me: discord.PermissionOverwrite(read_messages=True)
                }
                cat_applications = await guild.create_category("🎫｜APLICAÇÕES", overwrites=overwrites)

            # 2. Create Channels
            # Register Channel
            chan_register = discord.utils.get(guild.text_channels, name="🛡️｜registro", category=cat_recruitment)
            if not chan_register:
                chan_register = await guild.create_text_channel("🛡️｜registro", category=cat_recruitment)

            # Logs Channel
            chan_logs = discord.utils.get(guild.text_channels, name="📜｜logs-recrutamento", category=cat_applications)
            if not chan_logs:
                chan_logs = await guild.create_text_channel("📜｜logs-recrutamento", category=cat_applications)

            # 3. Save to DB (AsyncPG)
            # Upsert logic in SQL
            query = """
                INSERT INTO server_configs (server_id, category_tickets, channel_commands, channel_logs)
                VALUES ($1, $2, $3, $4)
                ON CONFLICT (server_id) 
                DO UPDATE SET 
                    category_tickets = EXCLUDED.category_tickets,
                    channel_commands = EXCLUDED.channel_commands,
                    channel_logs = EXCLUDED.channel_logs;
            """
            await self.bot.pool.execute(query, guild.id, cat_applications.id, chan_register.id, chan_logs.id)

            await interaction.followup.send(
                f"Estrutura construída com sucesso!\n"
                f"Categoria de Recrutamento: {cat_recruitment.mention}\n"
                f"Categoria de Aplicações: {cat_applications.mention}\n"
                f"Canal de Registro: {chan_register.mention}\n"
                f"Canal de Logs: {chan_logs.mention}",
                ephemeral=True
            )

        except Exception as e:
            self.logger.error(f"Error building structure: {e}")
            await interaction.followup.send(f"Falha ao construir estrutura: {e}", ephemeral=True)

    @app_commands.command(name="configurar_modo", description="Configura o modo de operação do bot (Guilda ou Aliança)")
    @app_commands.describe(modo="O modo de operação", alliance_id="ID da Aliança (Obrigatório se modo for ALLIANCE)")
    @app_commands.choices(modo=[
        app_commands.Choice(name="Guilda (Sistema de Tickets)", value="GUILD"),
        app_commands.Choice(name="Aliança (Convite Rápido)", value="ALLIANCE")
    ])
    @app_commands.checks.has_permissions(administrator=True)
    async def configurar_modo(self, interaction: discord.Interaction, modo: app_commands.Choice[str], alliance_id: str = None):
        await interaction.response.defer(ephemeral=True)
        
        if modo.value == "ALLIANCE" and not alliance_id:
            await interaction.followup.send("❌ Para o modo **Aliança**, você DEVE fornecer o `alliance_id`.", ephemeral=True)
            return

        try:
            query = """
                INSERT INTO server_configs (server_id, server_mode, albion_alliance_id)
                VALUES ($1, $2, $3)
                ON CONFLICT (server_id)
                DO UPDATE SET
                    server_mode = EXCLUDED.server_mode,
                    albion_alliance_id = EXCLUDED.albion_alliance_id;
            """
            await self.bot.pool.execute(query, interaction.guild.id, modo.value, alliance_id)

            msg = f"✅ Modo configurado para **{modo.name}**."
            if alliance_id:
                msg += f"\nID da Aliança: `{alliance_id}`"
            
            await interaction.followup.send(msg, ephemeral=True)

        except Exception as e:
            self.logger.error(f"Error configuring mode: {e}")
            await interaction.followup.send(f"Falha ao configurar modo: {e}", ephemeral=True)

async def setup(bot):
    await bot.add_cog(StructureBuilder(bot))
