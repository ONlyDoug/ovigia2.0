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
                    # We will add staff roles later or user needs to configure them
                }
                cat_applications = await guild.create_category("🎫｜APLICAÇÕES", overwrites=overwrites)

            # 2. Create Channels
            # Register Channel
            chan_register = discord.utils.get(guild.text_channels, name="🛡️｜registro", category=cat_recruitment)
            if not chan_register:
                chan_register = await guild.create_text_channel("🛡️｜registro", category=cat_recruitment)

            # Logs Channel
            # Ideally this should be in a Staff category, but for now we put it in Recruitment or create a new one?
            # Prompt says "Canal 📜｜logs-recrutamento". Let's put it in Applications category for privacy.
            chan_logs = discord.utils.get(guild.text_channels, name="📜｜logs-recrutamento", category=cat_applications)
            if not chan_logs:
                chan_logs = await guild.create_text_channel("📜｜logs-recrutamento", category=cat_applications)

            # 3. Save to DB
            # We need to upsert into server_configs
            data = {
                "server_id": guild.id,
                "category_tickets": cat_applications.id,
                "channel_commands": chan_register.id, # Using register channel as commands channel for now
                "channel_logs": chan_logs.id
            }
            
            # Check if config exists
            existing = self.bot.supabase.table("server_configs").select("server_id").eq("server_id", guild.id).execute()
            if not existing.data:
                self.bot.supabase.table("server_configs").insert(data).execute()
            else:
                self.bot.supabase.table("server_configs").update(data).eq("server_id", guild.id).execute()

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
            data = {
                "server_id": interaction.guild.id,
                "server_mode": modo.value,
                "albion_alliance_id": alliance_id
            }
            
            # Upsert config
            # Check if exists first to avoid overwriting other fields if we used simple upsert without fetching, 
            # but upsert in supabase usually merges if we don't specify otherwise? 
            # Actually supabase-py upsert replaces the row if primary key matches unless we handle it carefully.
            # To be safe and keep other fields (like channel IDs), we should update if exists, or insert if not.
            
            existing = self.bot.supabase.table("server_configs").select("*").eq("server_id", interaction.guild.id).execute()
            if existing.data:
                self.bot.supabase.table("server_configs").update(data).eq("server_id", interaction.guild.id).execute()
            else:
                self.bot.supabase.table("server_configs").insert(data).execute()

            msg = f"✅ Modo configurado para **{modo.name}**."
            if alliance_id:
                msg += f"\nID da Aliança: `{alliance_id}`"
            
            await interaction.followup.send(msg, ephemeral=True)

        except Exception as e:
            self.logger.error(f"Error configuring mode: {e}")
            await interaction.followup.send(f"Falha ao configurar modo: {e}", ephemeral=True)

async def setup(bot):
    await bot.add_cog(StructureBuilder(bot))
