import os, sqlite3, logging
from datetime import timedelta
import discord
from discord import app_commands
from discord.ext import commands

log = logging.getLogger("lia.admin")
DB_PATH = os.getenv("DATABASE_PATH", "lia_memory.sqlite3")

def db():
    con = sqlite3.connect(DB_PATH)
    con.execute("CREATE TABLE IF NOT EXISTS lia_admin_owners(guild_id INTEGER PRIMARY KEY, owner_id INTEGER NOT NULL)")
    con.execute("CREATE TABLE IF NOT EXISTS lia_welcome(guild_id INTEGER PRIMARY KEY, channel_id INTEGER NOT NULL, message TEXT NOT NULL)")
    con.commit()
    return con

def authorised(i):
    if not i.guild: return False
    with db() as con:
        row = con.execute("SELECT owner_id FROM lia_admin_owners WHERE guild_id=?", (i.guild.id,)).fetchone()
    return bool(row and row[0] == i.user.id)

def owner_only():
    async def predicate(i):
        if not authorised(i):
            raise app_commands.CheckFailure("Acción reservada al propietario autorizado de LIA.")
        return True
    return app_commands.check(predicate)

class ConfirmView(discord.ui.View):
    def __init__(self, requester_id, action):
        super().__init__(timeout=45)
        self.requester_id, self.action = requester_id, action

    @discord.ui.button(label="Confirmar", style=discord.ButtonStyle.danger)
    async def confirm(self, i: discord.Interaction, button):
        if i.user.id != self.requester_id or not authorised(i):
            await i.response.send_message("No estás autorizado para confirmar esta acción.", ephemeral=True); return
        try:
            result = await self.action()
            await i.response.edit_message(content=f"Acción realizada: {result}", view=None)
        except discord.Forbidden:
            await i.response.edit_message(content="Discord ha denegado la acción. Revisa permisos y jerarquía del bot.", view=None)
        except discord.HTTPException as exc:
            await i.response.edit_message(content=f"Discord no pudo completar la acción: {exc}", view=None)

    @discord.ui.button(label="Cancelar", style=discord.ButtonStyle.secondary)
    async def cancel(self, i: discord.Interaction, button):
        if i.user.id != self.requester_id:
            await i.response.send_message("Solo quien solicitó la acción puede cancelarla.", ephemeral=True); return
        await i.response.edit_message(content="Acción cancelada.", view=None)

class LiaAdmin(commands.Cog):
    def __init__(self, bot): self.bot = bot

    @app_commands.command(name="lia_dueno", description="Configura la cuenta autorizada para administrar mediante LIA")
    async def lia_dueno(self, i: discord.Interaction, usuario: discord.Member):
        if not i.guild or i.user.id != i.guild.owner_id:
            await i.response.send_message("Solo el propietario real del servidor puede configurar este acceso.", ephemeral=True); return
        if usuario.bot:
            await i.response.send_message("No puedes asignar un bot.", ephemeral=True); return
        with db() as con:
            con.execute("INSERT INTO lia_admin_owners VALUES(?,?) ON CONFLICT(guild_id) DO UPDATE SET owner_id=excluded.owner_id", (i.guild.id, usuario.id))
        await i.response.send_message(f"Propietario autorizado configurado: {usuario.mention}. Solo esa cuenta podrá ejecutar las acciones administrativas de LIA. El propietario real del servidor conserva la capacidad de cambiar esta configuración.", ephemeral=True)

    @app_commands.command(name="lia_estado_admin", description="Consulta quién está autorizado para administrar con LIA")
    @app_commands.checks.has_permissions(manage_guild=True)
    async def lia_estado_admin(self, i: discord.Interaction):
        with db() as con: row = con.execute("SELECT owner_id FROM lia_admin_owners WHERE guild_id=?", (i.guild.id,)).fetchone()
        member = i.guild.get_member(row[0]) if row else None
        await i.response.send_message(f"Propietario autorizado: {member.mention if member else 'No configurado'}.", ephemeral=True)

    @app_commands.command(name="lia_crear_categoria", description="Crea una categoría")
    @owner_only()
    async def lia_crear_categoria(self, i: discord.Interaction, nombre: str):
        await i.response.defer(ephemeral=True)
        c = await i.guild.create_category(nombre, reason=f"LIA solicitado por {i.user}")
        await i.followup.send(f"Categoría creada: **{c.name}**.")

    @app_commands.command(name="lia_crear_canal", description="Crea un canal de texto")
    @owner_only()
    async def lia_crear_canal(self, i: discord.Interaction, nombre: str, categoria: discord.CategoryChannel = None):
        await i.response.defer(ephemeral=True)
        c = await i.guild.create_text_channel(nombre, category=categoria, reason=f"LIA solicitado por {i.user}")
        await i.followup.send(f"Canal creado: {c.mention}.")

    @app_commands.command(name="lia_borrar_canal", description="Elimina un canal con confirmación")
    @owner_only()
    async def lia_borrar_canal(self, i: discord.Interaction, canal: discord.TextChannel):
        async def action():
            await canal.delete(reason=f"LIA confirmado por {i.user}")
            return "canal eliminado."
        await i.response.send_message(f"Vas a eliminar permanentemente {canal.mention}. ¿Confirmas?", ephemeral=True, view=ConfirmView(i.user.id, action))

    @app_commands.command(name="lia_crear_rol", description="Crea un rol sin permisos administrativos")
    @owner_only()
    async def lia_crear_rol(self, i: discord.Interaction, nombre: str, color_hex: str = "808080"):
        try: colour = discord.Colour(int(color_hex.strip().replace("#", ""), 16))
        except ValueError:
            await i.response.send_message("Color no válido. Usa un hexadecimal como #A78BFA.", ephemeral=True); return
        await i.response.defer(ephemeral=True)
        role = await i.guild.create_role(name=nombre, colour=colour, reason=f"LIA solicitado por {i.user}")
        await i.followup.send(f"Rol creado: {role.mention}. Sin permisos especiales.")

    @app_commands.command(name="lia_dar_rol", description="Asigna un rol a un miembro")
    @owner_only()
    async def lia_dar_rol(self, i: discord.Interaction, usuario: discord.Member, rol: discord.Role):
        if rol >= i.guild.me.top_role:
            await i.response.send_message("No puedo gestionar ese rol por la jerarquía del bot.", ephemeral=True); return
        await i.response.defer(ephemeral=True)
        await usuario.add_roles(rol, reason=f"LIA solicitado por {i.user}")
        await i.followup.send(f"Rol {rol.mention} asignado a {usuario.mention}.")

    @app_commands.command(name="lia_quitar_rol", description="Retira un rol a un miembro")
    @owner_only()
    async def lia_quitar_rol(self, i: discord.Interaction, usuario: discord.Member, rol: discord.Role):
        if rol >= i.guild.me.top_role:
            await i.response.send_message("No puedo gestionar ese rol por la jerarquía del bot.", ephemeral=True); return
        await i.response.defer(ephemeral=True)
        await usuario.remove_roles(rol, reason=f"LIA solicitado por {i.user}")
        await i.followup.send(f"Rol {rol.mention} retirado de {usuario.mention}.")

    @app_commands.command(name="lia_timeout", description="Aplica un timeout a un miembro")
    @owner_only()
    async def lia_timeout(self, i: discord.Interaction, usuario: discord.Member, minutos: app_commands.Range[int, 1, 40320], motivo: str):
        if usuario.top_role >= i.guild.me.top_role:
            await i.response.send_message("No puedo moderar a ese miembro por la jerarquía.", ephemeral=True); return
        await i.response.defer(ephemeral=True)
        await usuario.timeout(discord.utils.utcnow() + timedelta(minutes=minutos), reason=motivo)
        await i.followup.send(f"Timeout aplicado a {usuario.mention} durante {minutos} minutos.")

    @app_commands.command(name="lia_expulsar", description="Expulsa a un miembro con confirmación")
    @owner_only()
    async def lia_expulsar(self, i: discord.Interaction, usuario: discord.Member, motivo: str):
        if usuario.top_role >= i.guild.me.top_role:
            await i.response.send_message("No puedo expulsar a ese miembro por la jerarquía.", ephemeral=True); return
        async def action():
            await usuario.kick(reason=motivo); return f"{usuario} expulsado."
        await i.response.send_message(f"¿Confirmas expulsar a {usuario.mention}? Motivo: {motivo}", ephemeral=True, view=ConfirmView(i.user.id, action))

    @app_commands.command(name="lia_ban", description="Banea a un miembro con confirmación")
    @owner_only()
    async def lia_ban(self, i: discord.Interaction, usuario: discord.Member, motivo: str):
        if usuario.top_role >= i.guild.me.top_role:
            await i.response.send_message("No puedo banear a ese miembro por la jerarquía.", ephemeral=True); return
        async def action():
            await i.guild.ban(usuario, reason=motivo, delete_message_seconds=0); return f"{usuario} baneado."
        await i.response.send_message(f"¿Confirmas banear a {usuario.mention}? Motivo: {motivo}", ephemeral=True, view=ConfirmView(i.user.id, action))

    @app_commands.command(name="lia_limpiar", description="Borra mensajes recientes con confirmación")
    @owner_only()
    async def lia_limpiar(self, i: discord.Interaction, canal: discord.TextChannel, cantidad: app_commands.Range[int, 1, 100]):
        async def action():
            deleted = await canal.purge(limit=cantidad, reason=f"LIA limpieza confirmada por {i.user}")
            return f"{len(deleted)} mensajes eliminados de {canal.mention}. El borrado masivo no incluye mensajes de más de 14 días."
        await i.response.send_message(f"Vas a borrar hasta {cantidad} mensajes recientes de {canal.mention}. ¿Confirmas?", ephemeral=True, view=ConfirmView(i.user.id, action))

    @app_commands.command(name="lia_bienvenida", description="Configura el mensaje automático de bienvenida")
    @owner_only()
    @app_commands.describe(mensaje="Variables: {user}, {username}, {server}, {member_count}")
    async def lia_bienvenida(self, i: discord.Interaction, canal: discord.TextChannel, mensaje: str):
        with db() as con:
            con.execute("INSERT INTO lia_welcome VALUES(?,?,?) ON CONFLICT(guild_id) DO UPDATE SET channel_id=excluded.channel_id,message=excluded.message", (i.guild.id, canal.id, mensaje[:1800]))
        await i.response.send_message(f"Bienvenida configurada en {canal.mention}.", ephemeral=True)

    @commands.Cog.listener()
    async def on_member_join(self, member):
        with db() as con: row = con.execute("SELECT channel_id,message FROM lia_welcome WHERE guild_id=?", (member.guild.id,)).fetchone()
        if not row: return
        channel = member.guild.get_channel(row[0])
        if not channel: return
        msg = row[1].replace("{user}", member.mention).replace("{username}", member.display_name).replace("{server}", member.guild.name).replace("{member_count}", str(member.guild.member_count or 0))
        try: await channel.send(msg)
        except discord.HTTPException: log.exception("Error enviando bienvenida")

    @app_commands.command(name="lia_admin_ayuda", description="Lista las funciones administrativas de LIA")
    async def lia_admin_ayuda(self, i: discord.Interaction):
        await i.response.send_message(
            "**Administración de LIA**\n"
            "Acceso: /lia_dueno, /lia_estado_admin.\n"
            "Canales: /lia_crear_categoria, /lia_crear_canal, /lia_borrar_canal.\n"
            "Roles: /lia_crear_rol, /lia_dar_rol, /lia_quitar_rol.\n"
            "Moderación: /lia_timeout, /lia_expulsar, /lia_ban, /lia_limpiar.\n"
            "Bienvenida: /lia_bienvenida.\n"
            "Las acciones destructivas piden confirmación. El bot necesita permisos de Discord y un rol suficientemente alto.",
            ephemeral=True)

async def setup(bot):
    await bot.add_cog(LiaAdmin(bot))
