import discord
from discord.ext import commands
from discord import app_commands
import logging
from utils.albion_api import AlbionAPI

class RegistrationView(discord.ui.View):
    def __init__(self, bot, user_id, ign):
        super().__init__(timeout=None)
        self.bot = bot
        self.user_id = user_id
        self.ign = ign

    @discord.ui.button(label="✅ Aprovar", style=discord.ButtonStyle.green, custom_id="approve_btn")
    async def approve_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.handle_approval(interaction)

    @discord.ui.button(label="❌ Recusar", style=discord.ButtonStyle.red, custom_id="reject_btn")
    async def reject_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.handle_rejection(interaction)

    async def handle_approval(self, interaction: discord.Interaction):
        # 1. Validate permissions
        query = "SELECT * FROM server_configs WHERE server_id = $1"
        config = await self.bot.pool.fetchrow(query, interaction.guild.id)
        
        if not config:
            await interaction.response.send_message("Configuração do servidor não encontrada.", ephemeral=True)
            return
        
        admin_role_id = config['admin_role_id']
        support_role_id = config['support_role_id']
        
        user_roles = [r.id for r in interaction.user.roles]
        if not (admin_role_id in user_roles or support_role_id in user_roles or interaction.user.guild_permissions.administrator):
            await interaction.response.send_message("Você não tem permissão para aprovar aplicações.", ephemeral=True)
            return

        await interaction.response.defer()

        try:
            # 2. Assign Member Role / Remove Guest Role
            member_role_id = config['member_role_id']
            guest_role_id = config['guest_role_id']
            
            target_member = interaction.guild.get_member(self.user_id)
            if target_member:
                if member_role_id:
                    role = interaction.guild.get_role(member_role_id)
                    if role:
                        await target_member.add_roles(role)
                
                if guest_role_id:
                    role = interaction.guild.get_role(guest_role_id)
                    if role:
                        await target_member.remove_roles(role)

                # 3. Change Nickname
                try:
                    await target_member.edit(nick=f"{self.ign}")
                except discord.Forbidden:
                    await interaction.followup.send("Não foi possível alterar o apelido (Permissões Insuficientes).", ephemeral=True)

            # 4. Update DB
            update_query = "UPDATE applications SET status = 'APPROVED' WHERE ticket_channel_id = $1"
            await self.bot.pool.execute(update_query, interaction.channel.id)
            
            # 5. Log
            log_channel_id = config['channel_logs']
            if log_channel_id:
                log_channel = interaction.guild.get_channel(log_channel_id)
                if log_channel:
                    await log_channel.send(f"✅ Aplicação de **{self.ign}** aprovada por {interaction.user.mention}.")

            # 6. Delete Channel
            await interaction.channel.delete()

        except Exception as e:
            await interaction.followup.send(f"Erro ao aprovar: {e}", ephemeral=True)

    async def handle_rejection(self, interaction: discord.Interaction):
        # Validate permissions
        query = "SELECT * FROM server_configs WHERE server_id = $1"
        config = await self.bot.pool.fetchrow(query, interaction.guild.id)
        if not config:
            return
        
        admin_role_id = config['admin_role_id']
        support_role_id = config['support_role_id']
        
        user_roles = [r.id for r in interaction.user.roles]
        if not (admin_role_id in user_roles or support_role_id in user_roles or interaction.user.guild_permissions.administrator):
            await interaction.response.send_message("Você não tem permissão para recusar aplicações.", ephemeral=True)
            return

        await interaction.response.defer()
        try:
            # 1. Update DB
            update_query = "UPDATE applications SET status = 'REJECTED' WHERE ticket_channel_id = $1"
            await self.bot.pool.execute(update_query, interaction.channel.id)
            
            # 2. Log
            log_channel_id = config['channel_logs']
            if log_channel_id:
                log_channel = interaction.guild.get_channel(log_channel_id)
                if log_channel:
                    await log_channel.send(f"❌ Aplicação de **{self.ign}** recusada por {interaction.user.mention}.")

            # 3. Delete Channel
            await interaction.channel.delete()
        except Exception as e:
            await interaction.followup.send(f"Erro ao recusar: {e}", ephemeral=True)


class Registration(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.albion_api = AlbionAPI()
        self.logger = logging.getLogger("Registration")

    @app_commands.command(name="register", description="Registrar-se na guilda")
    async def register(self, interaction: discord.Interaction, ign: str):
        await interaction.response.defer(ephemeral=True)
        
        try:
            # A. Initial Verification
            # 1. Check Blacklist
            blacklist_query = "SELECT * FROM blacklist WHERE server_id = $1 AND albion_ign = $2"
            blacklist = await self.bot.pool.fetchrow(blacklist_query, interaction.guild.id, ign)
            if blacklist:
                await interaction.followup.send(f"🚫 **{ign}** está na lista negra.", ephemeral=True)
                return

            # 2. Fetch Albion Data
            player_data = await self.albion_api.get_player_info(ign)
            if not player_data:
                await interaction.followup.send(f"❌ Jogador **{ign}** não encontrado na API do Albion Online.", ephemeral=True)
                return

            # 3. Check Server Mode
            config_query = "SELECT * FROM server_configs WHERE server_id = $1"
            config = await self.bot.pool.fetchrow(config_query, interaction.guild.id)
            if not config:
                await interaction.followup.send("Configuração do servidor não encontrada. Por favor, execute /setup_structure primeiro.", ephemeral=True)
                return
            
            server_mode = config.get('server_mode', 'GUILD')

            if server_mode == 'GUILD':
                await self.handle_guild_mode(interaction, config, player_data, ign)
            elif server_mode == 'ALLIANCE':
                await self.handle_alliance_mode(interaction, config, player_data, ign)
            else:
                await interaction.followup.send(f"Modo de servidor desconhecido: {server_mode}", ephemeral=True)

        except Exception as e:
            self.logger.error(f"Error in register: {e}")
            await interaction.followup.send(f"Ocorreu um erro: {e}", ephemeral=True)

    async def handle_guild_mode(self, interaction: discord.Interaction, config, player_data, ign):
        # 1. Check for existing OPEN tickets
        app_query = "SELECT * FROM applications WHERE discord_user_id = $1 AND status = 'OPEN'"
        existing_app = await self.bot.pool.fetchrow(app_query, interaction.user.id)
        
        if existing_app:
            # Check if channel still exists
            ticket_id = existing_app['ticket_channel_id']
            channel = interaction.guild.get_channel(ticket_id)
            if channel:
                await interaction.followup.send(f"Você já tem um ticket aberto: {channel.mention}", ephemeral=True)
                return
            else:
                # Cleanup invalid entry
                await self.bot.pool.execute("UPDATE applications SET status = 'CLOSED' WHERE id = $1", existing_app['id'])

        # 2. Create Ticket Channel
        category_id = config.get('category_tickets')
        category = interaction.guild.get_channel(category_id)
        
        if not category:
            await interaction.followup.send("Categoria de tickets não encontrada. Contate um administrador.", ephemeral=True)
            return

        # Permissions
        overwrites = {
            interaction.guild.default_role: discord.PermissionOverwrite(read_messages=False),
            interaction.user: discord.PermissionOverwrite(read_messages=True, send_messages=True),
            interaction.guild.me: discord.PermissionOverwrite(read_messages=True, send_messages=True)
        }
        
        # Add staff roles
        admin_role_id = config.get('admin_role_id')
        support_role_id = config.get('support_role_id')
        
        if admin_role_id:
            role = interaction.guild.get_role(admin_role_id)
            if role:
                overwrites[role] = discord.PermissionOverwrite(read_messages=True, send_messages=True)
        if support_role_id:
            role = interaction.guild.get_role(support_role_id)
            if role:
                overwrites[role] = discord.PermissionOverwrite(read_messages=True, send_messages=True)

        channel_name = f"app-{ign.lower().replace(' ', '-')}"
        ticket_channel = await interaction.guild.create_text_channel(channel_name, category=category, overwrites=overwrites)

        # 3. Populate Ticket
        embed = discord.Embed(title=f"Aplicação: {ign}", color=discord.Color.gold())
        embed.set_thumbnail(url="https://render.albiononline.com/v1/spell/SWORD_MORGANA_Q1.png") 
        
        embed.add_field(name="Guilda", value=player_data.get('GuildName', 'Nenhuma'), inline=True)
        embed.add_field(name="Aliança", value=player_data.get('AllianceName', 'Nenhuma'), inline=True)
        embed.add_field(name="Fama Total", value=f"{player_data.get('KillFame', 0) + player_data.get('LifetimeStatistics', {}).get('PvE', {}).get('Total', 0):,}", inline=False)
        
        # Fetching detailed stats
        detailed_stats = await self.albion_api.get_player_stats(player_data['Id'])
        if detailed_stats:
            pve_total = detailed_stats.get('LifetimeStatistics', {}).get('PvE', {}).get('Total', 0)
            pvp_total = detailed_stats.get('KillFame', 0)
            total_fame = pve_total + pvp_total + detailed_stats.get('CraftingFame', 0) + detailed_stats.get('GatheringFame', 0)
            
            embed.add_field(name="Fama PvE", value=f"{pve_total:,}", inline=True)
            embed.add_field(name="Fama PvP", value=f"{pvp_total:,}", inline=True)
        else:
            pve_total = 0
            pvp_total = player_data.get('KillFame', 0)
            total_fame = 0

        view = RegistrationView(self.bot, interaction.user.id, ign)
        await ticket_channel.send(content=f"Olá {interaction.user.mention}, um oficial irá atendê-lo em breve.", embed=embed, view=view)

        # 4. Save to DB
        insert_query = """
            INSERT INTO applications (server_id, discord_user_id, albion_ign, ticket_channel_id, total_fame, pve_fame, pvp_fame, guild_name_at_time, status)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, 'OPEN')
        """
        await self.bot.pool.execute(insert_query, interaction.guild.id, interaction.user.id, ign, ticket_channel.id, total_fame, pve_total, pvp_total, player_data.get('GuildName'))

        await interaction.followup.send(f"Ticket criado: {ticket_channel.mention}", ephemeral=True)

    async def handle_alliance_mode(self, interaction: discord.Interaction, config, player_data, ign):
        # Check if alliance matches
        target_alliance_id = config.get('albion_alliance_id')
        player_alliance_id = player_data.get('AllianceId')

        if target_alliance_id and player_alliance_id == target_alliance_id:
            # Give role immediately
            member_role_id = config.get('alliance_member_role_id')
            if member_role_id:
                role = interaction.guild.get_role(member_role_id)
                if role:
                    await interaction.user.add_roles(role)
                    try:
                        await interaction.user.edit(nick=f"[{player_data.get('GuildName', 'Ally')}] {ign}")
                    except:
                        pass
                    await interaction.followup.send(f"✅ Bem-vindo! Você foi verificado como membro da aliança.", ephemeral=True)
            else:
                await interaction.followup.send("Cargo de membro da aliança não configurado.", ephemeral=True)
        else:
            await interaction.followup.send("❌ Você não está na aliança necessária.", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Registration(bot))
