import discord
from discord.ext import commands
from discord import app_commands
import asyncio
import os
from datetime import datetime, timedelta
from database import Database
from keep_alive import keep_alive

# Start keep-alive server
keep_alive()

# Bot setup for slash commands
intents = discord.Intents.all()
bot = commands.Bot(command_prefix='!', intents=intents, help_command=None)

# Initialize database
db = Database()

# Configuration
COLORS = {
    'red': 0xFF0066,
    'green': 0x00FF7F,
    'blue': 0x5865F2,
    'yellow': 0xFFD700,
    'purple': 0x800080,
    'pink': 0xFF69B4,
    'orange': 0xFFAA00
}

EMOJIS = {
    'chart': '📊',
    'arrow_up': '⬆️', 
    'arrow_down': '⬇️',
    'party': '🎉',
    'trophy': '🏆',
    'gift': '🎁',
    'tada': '🎊',
    'ticket': '🎫',
    'check': '✅',
    'cross': '❌',
    'wave': '👋'
}

class InviteBot(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.db = Database()
        self.invite_cache = {}

    async def cache_invites(self, guild):
        """Cache all guild invites for tracking"""
        try:
            invites = await guild.invites()
            self.invite_cache[guild.id] = {invite.code: invite.uses for invite in invites}
        except discord.Forbidden:
            print(f"No permission to view invites in {guild.name}")

    async def handle_member_join(self, member):
        """Handle member join and track invites"""
        guild = member.guild
        print(f"Member {member.display_name} joined {guild.name}")
        
        # Get current invites
        try:
            current_invites = await guild.invites()
            current_dict = {invite.code: invite.uses for invite in current_invites}
            
            # Initialize cache if it doesn't exist
            if guild.id not in self.invite_cache:
                print(f"Initializing invite cache for {guild.name}")
                self.invite_cache[guild.id] = {}
            
            # Compare with cache to find which invite was used
            inviter_found = False
            for code, uses in current_dict.items():
                if code in self.invite_cache[guild.id]:
                    if uses > self.invite_cache[guild.id][code]:
                        # Found the invite that was used
                        invite = discord.utils.get(current_invites, code=code)
                        if invite and invite.inviter:
                            print(f"Invite used by {member.display_name}: {code} by {invite.inviter.display_name}")
                            # Add invite to database
                            await self.db.add_invite(invite.inviter.id, guild.id, member.id)
                            
                            # Send welcome message if channel is set
                            welcome_channel_id = await self.db.get_welcome_channel(guild.id)
                            if welcome_channel_id:
                                channel = guild.get_channel(welcome_channel_id)
                                if channel:
                                    embed = discord.Embed(
                                        title=f"{EMOJIS['wave']} Welcome!",
                                        description=f"Welcome {member.mention} to **{guild.name}**!\n\nInvited by: {invite.inviter.mention}",
                                        color=COLORS['red']
                                    )
                                    embed.set_thumbnail(url=member.avatar.url if member.avatar else member.default_avatar.url)
                                    await channel.send(embed=embed)
                            inviter_found = True
                            break
                else:
                    # New invite code appeared, check if it has uses
                    if uses > 0:
                        invite = discord.utils.get(current_invites, code=code)
                        if invite and invite.inviter:
                            print(f"New invite used by {member.display_name}: {code} by {invite.inviter.display_name}")
                            await self.db.add_invite(invite.inviter.id, guild.id, member.id)
                            
                            welcome_channel_id = await self.db.get_welcome_channel(guild.id)
                            if welcome_channel_id:
                                channel = guild.get_channel(welcome_channel_id)
                                if channel:
                                    embed = discord.Embed(
                                        title=f"{EMOJIS['wave']} Welcome!",
                                        description=f"Welcome {member.mention} to **{guild.name}**!\n\nInvited by: {invite.inviter.mention}",
                                        color=COLORS['red']
                                    )
                                    embed.set_thumbnail(url=member.avatar.url if member.avatar else member.default_avatar.url)
                                    await channel.send(embed=embed)
                            inviter_found = True
                            break
            
            if not inviter_found:
                print(f"Could not determine inviter for {member.display_name}")
                # Send welcome without inviter if channel is set
                welcome_channel_id = await self.db.get_welcome_channel(guild.id)
                if welcome_channel_id:
                    channel = guild.get_channel(welcome_channel_id)
                    if channel:
                        embed = discord.Embed(
                            title=f"{EMOJIS['wave']} Welcome!",
                            description=f"Welcome {member.mention} to **{guild.name}**!",
                            color=COLORS['red']
                        )
                        embed.set_thumbnail(url=member.avatar.url if member.avatar else member.default_avatar.url)
                        await channel.send(embed=embed)
            
            # Update cache
            self.invite_cache[guild.id] = current_dict
            
        except discord.Forbidden:
            print(f"No permission to track invites in {guild.name}")
        except Exception as e:
            print(f"Error tracking invite for {member.display_name}: {e}")

    async def handle_member_leave(self, member):
        """Handle member leave and update left invites"""
        guild = member.guild
        print(f"Member {member.display_name} left {guild.name}")
        
        try:
            # Use database method to handle member leave and update left count
            await self.db.handle_member_leave(guild.id, member.id)
            print(f"Updated left invite count for {member.display_name}'s inviter")
        except Exception as e:
            print(f"Error tracking member leave for {member.display_name}: {e}")

    @app_commands.command(name="invites", description="Check invite statistics for a user")
    async def invites_slash(self, interaction: discord.Interaction, member: discord.Member = None):
        """Check invite statistics - Updated to match screenshot exactly"""
        target_member = member if member else interaction.user
        if not isinstance(target_member, discord.Member):
            await interaction.response.send_message("This command can only be used in a server!", ephemeral=True)
            return
        
        # Get user invite stats from database
        stats = await self.db.get_user_invites(target_member.id, interaction.guild.id)
        
        # Create embed exactly matching the screenshot design
        embed = discord.Embed(color=0xFF0000)  # Red color for the left border
        
        # Set title with just the username (no role duplication since roles already have prefixes)
        embed.title = f"Invite Stats for {target_member.display_name}"
        
        # Format description exactly like the screenshot
        embed.description = f"**Joined:** {stats.get('total', 0)}\n"
        embed.description += f"**Left:** {stats.get('left', 0)}\n"
        embed.description += f"**Fake Invites (accounts < 7 days):** {stats.get('fake', 0)}\n"
        embed.description += f"**Net Invites:** {stats.get('net', 0)}"
        
        # Set thumbnail to user's avatar
        embed.set_thumbnail(url=target_member.display_avatar.url)
        
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="claimcheck", description="Check how many invites a user has claimed")
    async def claimcheck_slash(self, interaction: discord.Interaction, member: discord.Member = None):
        """Check claimed invites"""
        target_member = member if member else interaction.user
        if not isinstance(target_member, discord.Member):
            await interaction.response.send_message("This command can only be used in a server!", ephemeral=True)
            return
        
        # Get claimed invites from database
        stats = await self.db.get_user_invites(target_member.id, interaction.guild.id)
        claimed = stats.get('claimed', 0)
        
        embed = discord.Embed(
            title=f"{EMOJIS['chart']} Claim Check",
            description=f"@{target_member.display_name} has claimed **{claimed}** invite{'s' if claimed != 1 else ''}.",
            color=COLORS['blue']
        )
        
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="addclaims", description="Add claims to a user")
    @app_commands.describe(member="The member to add claims to", amount="Number of claims to add")
    async def addclaims_slash(self, interaction: discord.Interaction, member: discord.Member, amount: int):
        """Add claims to a user"""
        if not isinstance(interaction.user, discord.Member) or not interaction.user.guild_permissions.manage_guild:
            await interaction.response.send_message("You don't have permission to manage claims!", ephemeral=True)
            return
            
        if amount <= 0:
            await interaction.response.send_message("Amount must be greater than 0!", ephemeral=True)
            return
        
        # Add claims to database
        await self.db.add_claims(member.id, interaction.guild.id, amount)
        
        embed = discord.Embed(
            title="✅ Claims Added",
            description=f"Added **{amount}** claim{'s' if amount != 1 else ''} to {member.mention}",
            color=COLORS['green']
        )
        
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="removeclaims", description="Remove claims from a user")
    @app_commands.describe(member="The member to remove claims from", amount="Number of claims to remove")
    async def removeclaims_slash(self, interaction: discord.Interaction, member: discord.Member, amount: int):
        """Remove claims from a user"""
        if not isinstance(interaction.user, discord.Member) or not interaction.user.guild_permissions.manage_guild:
            await interaction.response.send_message("You don't have permission to manage claims!", ephemeral=True)
            return
            
        if amount <= 0:
            await interaction.response.send_message("Amount must be greater than 0!", ephemeral=True)
            return
        
        # Remove claims from database
        await self.db.remove_claims(member.id, interaction.guild.id, amount)
        
        embed = discord.Embed(
            title="❌ Claims Removed",
            description=f"Removed **{amount}** claim{'s' if amount != 1 else ''} from {member.mention}",
            color=COLORS['red']
        )
        
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="leaderboard", description="Display invite leaderboard")
    async def leaderboard_slash(self, interaction: discord.Interaction, limit: int = 10):
        """Display invite leaderboard"""
        if limit > 25:
            limit = 25
            
        leaderboard = await self.db.get_invite_leaderboard(interaction.guild.id, limit)
        
        if not leaderboard:
            await interaction.response.send_message("No invite data found!")
            return
            
        embed = discord.Embed(
            title=f"{EMOJIS['trophy']} Invite Leaderboard",
            color=COLORS['yellow']
        )
        
        description = ""
        for i, entry in enumerate(leaderboard, 1):
            try:
                user = self.bot.get_user(entry['user_id'])
                username = f"<@{entry['user_id']}>"
                
                # Format exactly like the image
                net = entry.get('net', 0)
                total = entry.get('total', 0)
                left = entry.get('left', 0)
                
                description += f"**{i}.** {username} → **{net}** (joined: {total}, left: {left})\n"
            except:
                continue
                
        embed.description = description
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="promote", description="Promote a user to a specific role")
    @app_commands.describe(member="The member to promote", role="The role to assign")
    async def promote_slash(self, interaction: discord.Interaction, member: discord.Member, role: discord.Role):
        """Promote a user with exact formatting from image"""
        if not isinstance(interaction.user, discord.Member) or not interaction.user.guild_permissions.manage_roles:
            await interaction.response.send_message("You don't have permission to manage roles!", ephemeral=True)
            return
            
        try:
            if role in member.roles:
                await interaction.response.send_message(f"{member.display_name} already has the {role.name} role!", ephemeral=True)
                return
                
            await member.add_roles(role)
            
            # Log the promotion
            await self.db.add_staff_action(
                interaction.guild.id, 
                member.id, 
                "promotion", 
                "member", 
                role.name, 
                interaction.user.id
            )
            
            # Create embed exactly matching the promotion image
            embed = discord.Embed(
                title="⬆️ Staff Promotion ⬆️",
                description=f"<@{member.id}> Has Been PROMOTED to {role.mention}\nPromoted By: <@{interaction.user.id}>",
                color=0x00FF00,  # Green color for promotion
                timestamp=datetime.now()
            )
            
            # Set the promoted member's avatar as thumbnail
            embed.set_thumbnail(url=member.display_avatar.url)
            
            # Set footer with moderator info
            embed.set_footer(text=f"Updated by {interaction.user.display_name}", icon_url=interaction.user.display_avatar.url)
            
            # Get staff log channel or send to current channel
            staff_log_channel_id = await self.db.get_staff_log_channel(interaction.guild.id)
            if staff_log_channel_id:
                log_channel = interaction.guild.get_channel(staff_log_channel_id)
                if log_channel:
                    await log_channel.send(embed=embed)
                    await interaction.response.send_message(f"✅ {member.display_name} has been promoted to {role.name}!", ephemeral=True)
                else:
                    await interaction.response.send_message(embed=embed)
            else:
                await interaction.response.send_message(embed=embed)
            
        except discord.Forbidden:
            await interaction.response.send_message("I don't have permission to assign that role!", ephemeral=True)
        except Exception as e:
            await interaction.response.send_message(f"An error occurred: {str(e)}", ephemeral=True)

    @app_commands.command(name="demote", description="Remove a role from a user")
    @app_commands.describe(member="The member to demote", role="The role to remove")
    async def demote_slash(self, interaction: discord.Interaction, member: discord.Member, role: discord.Role):
        """Demote a user with exact formatting from image"""
        if not isinstance(interaction.user, discord.Member) or not interaction.user.guild_permissions.manage_roles:
            await interaction.response.send_message("You don't have permission to manage roles!", ephemeral=True)
            return
            
        try:
            if role not in member.roles:
                await interaction.response.send_message(f"{member.display_name} doesn't have the {role.name} role!", ephemeral=True)
                return
                
            await member.remove_roles(role)
            
            # Log the demotion
            await self.db.add_staff_action(
                interaction.guild.id, 
                member.id, 
                "demotion", 
                role.name, 
                "member", 
                interaction.user.id
            )
            
            # Create embed exactly matching the demotion image
            embed = discord.Embed(
                title="⬇️ Staff Demotion ⬇️",
                description=f"<@{member.id}> Has Been DEMOTED from {role.mention}\nDemoted By: <@{interaction.user.id}>",
                color=0xFF0000,  # Red color for demotion
                timestamp=datetime.now()
            )
            
            # Set the demoted member's avatar as thumbnail
            embed.set_thumbnail(url=member.display_avatar.url)
            
            # Set footer with moderator info
            embed.set_footer(text=f"Updated by {interaction.user.display_name}", icon_url=interaction.user.display_avatar.url)
            
            # Get staff log channel or send to current channel
            staff_log_channel_id = await self.db.get_staff_log_channel(interaction.guild.id)
            if staff_log_channel_id:
                log_channel = interaction.guild.get_channel(staff_log_channel_id)
                if log_channel:
                    await log_channel.send(embed=embed)
                    await interaction.response.send_message(f"✅ {member.display_name} has been demoted from {role.name}!", ephemeral=True)
                else:
                    await interaction.response.send_message(embed=embed)
            else:
                await interaction.response.send_message(embed=embed)
            
        except discord.Forbidden:
            await interaction.response.send_message("I don't have permission to remove that role!", ephemeral=True)
        except Exception as e:
            await interaction.response.send_message(f"An error occurred: {str(e)}", ephemeral=True)

    @app_commands.command(name="setstafflog", description="Set the staff log channel for promotions/demotions")
    @app_commands.describe(channel="The channel for staff logs")
    async def setstafflog_slash(self, interaction: discord.Interaction, channel: discord.TextChannel):
        """Set staff log channel"""
        if not isinstance(interaction.user, discord.Member) or not interaction.user.guild_permissions.manage_guild:
            await interaction.response.send_message("You don't have permission to manage server settings!", ephemeral=True)
            return
            
        await self.db.set_staff_log_channel(interaction.guild.id, channel.id)
        
        embed = discord.Embed(
            title="✅ Staff Log Channel Set",
            description=f"Staff promotion/demotion logs will now be sent to {channel.mention}",
            color=COLORS['green']
        )
        
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="setmodlogs", description="Set the moderation logs channel")
    @app_commands.describe(channel="The channel for moderation logs")
    async def setmodlogs_slash(self, interaction: discord.Interaction, channel: discord.TextChannel):
        """Set moderation logs channel"""
        if not isinstance(interaction.user, discord.Member) or not interaction.user.guild_permissions.manage_guild:
            await interaction.response.send_message("You don't have permission to manage server settings!", ephemeral=True)
            return
            
        await self.db.set_mod_log_channel(interaction.guild.id, channel.id)
        
        embed = discord.Embed(
            title="✅ Moderation Logs Channel Set",
            description=f"Moderation logs will now be sent to {channel.mention}",
            color=COLORS['green']
        )
        
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="syncinvites", description="Sync invite statistics (admin only)")
    async def syncinvites_slash(self, interaction: discord.Interaction):
        """Manually sync invite statistics for the server"""
        if not isinstance(interaction.user, discord.Member) or not interaction.user.guild_permissions.manage_guild:
            await interaction.response.send_message("You don't have permission to sync invites!", ephemeral=True)
            return
            
        await interaction.response.defer(ephemeral=True)
        
        try:
            # Cache current invites
            await self.cache_invites(interaction.guild)
            
            embed = discord.Embed(
                title="✅ Invites Synced",
                description=f"Successfully synced invite data for **{interaction.guild.name}**\nInvite tracking is now active.",
                color=COLORS['green']
            )
            
            await interaction.followup.send(embed=embed, ephemeral=True)
            
        except Exception as e:
            embed = discord.Embed(
                title="❌ Sync Failed",
                description=f"Failed to sync invites: {str(e)}",
                color=COLORS['red']
            )
            await interaction.followup.send(embed=embed, ephemeral=True)

    @app_commands.command(name="gcreate", description="Create a new giveaway")
    @app_commands.describe(
        prize="What you're giving away",
        duration="Duration (e.g., 1h, 30m, 2d)",
        winners="Number of winners",
        channel="Channel to host the giveaway (optional)"
    )
    async def giveaway_create(self, interaction: discord.Interaction, prize: str, duration: str, winners: int = 1, channel: discord.TextChannel = None):
        """Create a comprehensive giveaway"""
        if not isinstance(interaction.user, discord.Member) or not interaction.user.guild_permissions.manage_guild:
            await interaction.response.send_message("You don't have permission to create giveaways!", ephemeral=True)
            return
            
        if winners <= 0:
            await interaction.response.send_message("Number of winners must be greater than 0!", ephemeral=True)
            return
            
        # Parse duration
        try:
            duration_minutes = self.parse_duration(duration)
            if duration_minutes <= 0:
                raise ValueError("Invalid duration")
        except:
            await interaction.response.send_message("Invalid duration format! Use formats like: 1h, 30m, 2d, 1h30m", ephemeral=True)
            return
            
        end_time = datetime.now() + timedelta(minutes=duration_minutes)
        target_channel = channel or interaction.channel
        
        # Create giveaway in database
        giveaway_id = await self.db.create_giveaway(
            interaction.guild.id,
            interaction.user.id,
            "Giveaway",
            prize,
            0,  # entries
            winners,
            end_time
        )
        
        embed = discord.Embed(
            title="🎉 GIVEAWAY 🎉",
            description=f"**Prize:** {prize}\n**Winners:** {winners}\n**Hosted by:** {interaction.user.mention}\n**Ends:** <t:{int(end_time.timestamp())}:R>\n\n**How to enter:**\nReact with 🎉 below!",
            color=0xFF0066
        )
        embed.set_footer(text=f"Giveaway ID: {giveaway_id} • {winners} winner{'s' if winners != 1 else ''}")
        embed.timestamp = end_time
        
        if channel:
            await interaction.response.send_message(f"Giveaway created in {channel.mention}!", ephemeral=True)
            message = await target_channel.send(embed=embed)
        else:
            await interaction.response.send_message(embed=embed)
            message = await interaction.original_response()
            
        await message.add_reaction("🎉")

    @app_commands.command(name="gend", description="End a giveaway early and pick winners")
    @app_commands.describe(giveaway_id="The ID of the giveaway to end")
    async def giveaway_end(self, interaction: discord.Interaction, giveaway_id: int):
        """End a giveaway early"""
        if not isinstance(interaction.user, discord.Member) or not interaction.user.guild_permissions.manage_guild:
            await interaction.response.send_message("You don't have permission to manage giveaways!", ephemeral=True)
            return
            
        giveaway = await self.db.get_giveaway(giveaway_id)
        if not giveaway or giveaway['guild_id'] != interaction.guild.id:
            await interaction.response.send_message("Giveaway not found!", ephemeral=True)
            return
            
        if giveaway['status'] == 'ended':
            await interaction.response.send_message("This giveaway has already ended!", ephemeral=True)
            return
            
        # Find the giveaway message and get participants
        participants = []
        async for channel in interaction.guild.text_channels:
            try:
                async for message in channel.history(limit=100):
                    if (message.embeds and 
                        message.embeds[0].footer and 
                        f"Giveaway ID: {giveaway_id}" in message.embeds[0].footer.text):
                        
                        for reaction in message.reactions:
                            if str(reaction.emoji) == "🎉":
                                async for user in reaction.users():
                                    if not user.bot:
                                        participants.append(user)
                        break
            except:
                continue
                
        if not participants:
            embed = discord.Embed(
                title="🎉 Giveaway Ended",
                description=f"**Prize:** {giveaway['prize']}\n**Winner:** No valid entries!",
                color=0xFF4444
            )
        else:
            import random
            winners_count = min(giveaway['winners'], len(participants))
            winners = random.sample(participants, winners_count)
            
            winner_mentions = [winner.mention for winner in winners]
            embed = discord.Embed(
                title="🎉 Giveaway Ended",
                description=f"**Prize:** {giveaway['prize']}\n**Winner{'s' if len(winners) != 1 else ''}:** {', '.join(winner_mentions)}\n\nCongratulations!",
                color=0x00FF7F
            )
            
        await interaction.response.send_message(embed=embed)
        
        # Update giveaway status
        await self.db.end_giveaway(giveaway_id)

    @app_commands.command(name="greroll", description="Reroll a giveaway to pick new winners")
    @app_commands.describe(giveaway_id="The ID of the giveaway to reroll")
    async def giveaway_reroll(self, interaction: discord.Interaction, giveaway_id: int):
        """Reroll a giveaway"""
        if not isinstance(interaction.user, discord.Member) or not interaction.user.guild_permissions.manage_guild:
            await interaction.response.send_message("You don't have permission to manage giveaways!", ephemeral=True)
            return
            
        giveaway = await self.db.get_giveaway(giveaway_id)
        if not giveaway or giveaway['guild_id'] != interaction.guild.id:
            await interaction.response.send_message("Giveaway not found!", ephemeral=True)
            return
            
        # Find participants from the giveaway message
        participants = []
        async for channel in interaction.guild.text_channels:
            try:
                async for message in channel.history(limit=100):
                    if (message.embeds and 
                        message.embeds[0].footer and 
                        f"Giveaway ID: {giveaway_id}" in message.embeds[0].footer.text):
                        
                        for reaction in message.reactions:
                            if str(reaction.emoji) == "🎉":
                                async for user in reaction.users():
                                    if not user.bot:
                                        participants.append(user)
                        break
            except:
                continue
                
        if not participants:
            embed = discord.Embed(
                title="🔄 Giveaway Reroll",
                description=f"**Prize:** {giveaway['prize']}\n**Winner:** No valid entries to reroll!",
                color=0xFF4444
            )
        else:
            import random
            winners_count = min(giveaway['winners'], len(participants))
            new_winners = random.sample(participants, winners_count)
            
            winner_mentions = [winner.mention for winner in new_winners]
            embed = discord.Embed(
                title="🔄 Giveaway Reroll",
                description=f"**Prize:** {giveaway['prize']}\n**New Winner{'s' if len(new_winners) != 1 else ''}:** {', '.join(winner_mentions)}\n\nCongratulations!",
                color=0xFFD700
            )
            
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="glist", description="List all active giveaways")
    async def giveaway_list(self, interaction: discord.Interaction):
        """List all active giveaways"""
        giveaways = await self.db.get_active_giveaways(interaction.guild.id)
        
        if not giveaways:
            await interaction.response.send_message("No active giveaways found!")
            return
            
        embed = discord.Embed(
            title="🎁 Active Giveaways",
            color=0x5865F2
        )
        
        for giveaway in giveaways[:10]:  # Limit to 10
            end_time = datetime.fromisoformat(giveaway['end_time'].replace('Z', '+00:00')) if isinstance(giveaway['end_time'], str) else giveaway['end_time']
            embed.add_field(
                name=f"ID: {giveaway['id']} - {giveaway['prize']}",
                value=f"Winners: {giveaway['winners']}\nEnds: <t:{int(end_time.timestamp())}:R>",
                inline=True
            )
            
        await interaction.response.send_message(embed=embed)

    def parse_duration(self, duration_str: str) -> int:
        """Parse duration string like '1h30m' or '2d' into minutes"""
        duration_str = duration_str.lower().strip()
        total_minutes = 0
        
        import re
        # Match patterns like 1d, 2h, 30m
        patterns = {
            'd': 24 * 60,  # days to minutes
            'h': 60,       # hours to minutes  
            'm': 1         # minutes
        }
        
        for unit, multiplier in patterns.items():
            matches = re.findall(f'(\d+){unit}', duration_str)
            for match in matches:
                total_minutes += int(match) * multiplier
                
        return total_minutes

    @app_commands.command(name="setwelcome", description="Set the welcome channel")
    @app_commands.describe(channel="The channel for welcome messages")
    async def setwelcome_slash(self, interaction: discord.Interaction, channel: discord.TextChannel):
        """Set welcome channel"""
        if not isinstance(interaction.user, discord.Member) or not interaction.user.guild_permissions.manage_guild:
            await interaction.response.send_message("You don't have permission to manage server settings!", ephemeral=True)
            return
            
        await self.db.set_welcome_channel(interaction.guild.id, channel.id)
        
        embed = discord.Embed(
            title="✅ Welcome Channel Set",
            description=f"Welcome messages will now be sent to {channel.mention}",
            color=COLORS['green']
        )
        
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="testwelcome", description="Test the welcome message format")
    @app_commands.describe(member="Member to use for testing (optional)", inviter="Who invited them (optional)")
    async def testwelcome_slash(self, interaction: discord.Interaction, member: discord.Member = None, inviter: discord.Member = None):
        """Test welcome message"""
        if not isinstance(interaction.user, discord.Member) or not interaction.user.guild_permissions.manage_guild:
            await interaction.response.send_message("You don't have permission to test welcome messages!", ephemeral=True)
            return
            
        # Use provided member or default to command user
        test_member = member if member else interaction.user
        test_inviter = inviter if inviter else interaction.user
        
        # Create welcome embed exactly like the real one
        if inviter:
            embed = discord.Embed(
                title=f"{EMOJIS['wave']} Welcome!",
                description=f"Welcome {test_member.mention} to **{interaction.guild.name}**!\n\nInvited by: {test_inviter.mention}",
                color=COLORS['red']
            )
        else:
            embed = discord.Embed(
                title=f"{EMOJIS['wave']} Welcome!",
                description=f"Welcome {test_member.mention} to **{interaction.guild.name}**!",
                color=COLORS['red']
            )
        
        embed.set_thumbnail(url=test_member.avatar.url if test_member.avatar else test_member.default_avatar.url)
        embed.set_footer(text="This is a test welcome message")
        
        await interaction.response.send_message(embed=embed)

# Event handlers
@bot.event
async def on_ready():
    print(f'{bot.user} has connected to Discord!')
    
    # Initialize database
    await db.create_tables()
    
    # Add cog
    await bot.add_cog(InviteBot(bot))
    
    # Cache invites for all guilds
    for guild in bot.guilds:
        cog = bot.get_cog('InviteBot')
        if cog:
            await cog.cache_invites(guild)
    
    # Sync slash commands
    try:
        synced = await bot.tree.sync()
        print(f"Synced {len(synced)} command(s)")
    except Exception as e:
        print(f"Failed to sync commands: {e}")

@bot.event
async def on_member_join(member):
    """Handle member join"""
    cog = bot.get_cog('InviteBot')
    if cog:
        await cog.handle_member_join(member)

@bot.event
async def on_member_remove(member):
    """Handle member leave"""
    cog = bot.get_cog('InviteBot')
    if cog:
        await cog.handle_member_leave(member)

@bot.event
async def on_reaction_add(reaction, user):
    """Handle giveaway entries"""
    if user.bot:
        return
        
    if str(reaction.emoji) == "🎉":
        # Handle giveaway entry
        message = reaction.message
        if message.embeds and "Giveaway ID:" in message.embeds[0].footer.text:
            try:
                giveaway_id = int(message.embeds[0].footer.text.split(": ")[1])
                # Update entry count
                current_count = reaction.count - 1  # Subtract bot's reaction
                await db.update_giveaway_entries(giveaway_id, current_count)
            except:
                pass

# Run the bot
if __name__ == "__main__":
    token = os.getenv("DISCORD_BOT_TOKEN")
    bot.run(token)