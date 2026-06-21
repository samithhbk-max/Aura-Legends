import discord
from discord.ext import commands, tasks
import json
import random
import os
from datetime import datetime


# =========================
# BOT SETUP
# =========================

intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(
    command_prefix="!",
    intents=intents
)


# =========================
# FILE HANDLING
# =========================

def create_file(filename, default):
    if not os.path.exists(filename):
        with open(filename, "w") as f:
            json.dump(default, f, indent=4)


create_file("users.json", {})
create_file("cards_owned.json", {})
create_file("config.json", {})


with open("cards.json", "r") as f:
    card_list = json.load(f)


def load_json(filename):
    with open(filename, "r") as f:
        return json.load(f)


def save_json(filename, data):
    with open(filename, "w") as f:
        json.dump(data, f, indent=4)



# =========================
# CONFIG SYSTEM
# =========================

def load_config():
    return load_json("config.json")


def save_config(data):
    save_json("config.json", data)



# =========================
# CARD FUNCTIONS
# =========================

def generate_card():

    return random.choices(
        card_list,
        weights=[c["chance"] for c in card_list],
        k=1
    )[0]



def create_card_id(owned):

    card_id = str(random.randint(100000, 999999))

    while card_id in owned:
        card_id = str(random.randint(100000, 999999))

    return card_id



def create_owned_card(card, owner):

    owned = load_json("cards_owned.json")

    card_id = create_card_id(owned)

    owned[card_id] = {

        "name": card["name"],
        "owner": str(owner),
        "obtained": datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        ),

        "aura": card["aura"],
        "attack": card["attack"],
        "defense": card["defense"],
        "rank": card["rank"],
        "type": card["type"],
        "image": card["image"]
    }

    save_json(
        "cards_owned.json",
        owned
    )

    return card_id



# =========================
# CURRENT SPAWNS
# =========================

active_spawns = {}



async def send_spawn(channel):

    card = generate_card()

    active_spawns[channel.guild.id] = card


    file = discord.File(
        f"images/{card['image']}",
        filename=card["image"]
    )


    await channel.send(

        f"🔥 **AURA CARD SPAWNED!** 🔥\n\n"

        f"Name : **{card['name']}**\n"
        f"Aura : {card['aura']}\n"
        f"Attack : {card['attack']}\n"
        f"Defense : {card['defense']}\n"
        f"Rank : **{card['rank']}**\n"
        f"Type : **{card['type']}**\n\n"

        f"Use **!claim** to capture this card!",

        file=file
    )



# =========================
# READY EVENT
# =========================


@bot.event
async def on_ready():

    print(
        f"{bot.user} is Chillin!"
    )

    await bot.change_presence(

        status=discord.Status.idle,

        activity=discord.Game(
            "Checking your aura right now, yes YOU"
        )
    )


    auto_spawn.start()



# =========================
# ADMIN CONFIG
# =========================


@bot.command()
@commands.has_permissions(administrator=True)
async def config(ctx, channel: discord.TextChannel):

    configs = load_config()


    configs[str(ctx.guild.id)] = {

        "spawn_channel": channel.id

    }


    save_config(configs)


    await ctx.send(

        f"✅ Spawn channel set to {channel.mention}"

    )



# =========================
# ADMIN MANUAL SPAWN
# =========================


@bot.command()
@commands.has_permissions(administrator=True)
async def spawn(ctx):

    await send_spawn(ctx.channel)



# =========================
# AUTO SPAWN
# =========================


@tasks.loop(minutes=15)
async def auto_spawn():

    configs = load_config()


    for guild_id, data in configs.items():

        guild = bot.get_guild(
            int(guild_id)
        )


        if guild is None:
            continue


        channel = guild.get_channel(
            data["spawn_channel"]
        )


        if channel:

            await send_spawn(channel)

# =========================
# CLAIM SYSTEM
# =========================


@bot.command()
async def claim(ctx):

    guild_id = ctx.guild.id


    if guild_id not in active_spawns:

        await ctx.send(
            "❌ There is no card available to claim right now."
        )

        return



    card = active_spawns[guild_id]


    card_id = create_owned_card(
        card,
        ctx.author.id
    )


    users = load_json(
        "users.json"
    )


    user_id = str(
        ctx.author.id
    )


    if user_id not in users:

        users[user_id] = []



    users[user_id].append(
        card["name"]
    )


    save_json(
        "users.json",
        users
    )


    del active_spawns[guild_id]



    file = discord.File(
        f"images/{card['image']}",
        filename=card["image"]
    )



    await ctx.send(

        f"🎉 **CARD CLAIMED!** 🎉\n\n"

        f"Card ID : #{card_id}\n"
        f"Owner : {ctx.author.mention}\n\n"

        f"Name : **{card['name']}**\n"
        f"Aura : {card['aura']}\n"
        f"Attack : {card['attack']}\n"
        f"Defense : {card['defense']}\n"
        f"Rank : **{card['rank']}**\n"
        f"Type : **{card['type']}**",

        file=file

    )



# =========================
# COLLECTION
# =========================


@bot.command()
async def collection(ctx):

    owned = load_json(
        "cards_owned.json"
    )


    user_id = str(
        ctx.author.id
    )


    cards = []



    for card_id, card in owned.items():

        if card["owner"] == user_id:

            cards.append(

                f"#{card_id} - "
                f"{card['name']} "
                f"({card['rank']})"

            )



    if not cards:

        await ctx.send(
            "📚 You don't have any cards yet."
        )

        return



    await ctx.send(

        f"📚 **{ctx.author.name}'s Collection**\n\n"

        +
        "\n".join(cards)

    )



# =========================
# CARD INFO
# =========================


@bot.command()
async def cardinfo(ctx, card_id):

    owned = load_json(
        "cards_owned.json"
    )



    if card_id not in owned:

        await ctx.send(
            "❌ Card not found."
        )

        return



    card = owned[card_id]



    file = discord.File(

        f"images/{card['image']}",

        filename=card["image"]

    )



    await ctx.send(

        f"🃏 **CARD INFO**\n\n"

        f"ID : #{card_id}\n"
        f"Name : **{card['name']}**\n"
        f"Type : {card['type']}\n"
        f"Rank : **{card['rank']}**\n\n"

        f"Aura : {card['aura']}\n"
        f"Attack : {card['attack']}\n"
        f"Defense : {card['defense']}\n\n"

        f"Obtained : {card['obtained']}",

        file=file

    )



# =========================
# COMMAND ERROR HANDLING
# =========================


@config.error
async def config_error(ctx, error):

    if isinstance(
        error,
        commands.MissingPermissions
    ):

        await ctx.send(
            "❌ You need Administrator permission."
        )



    elif isinstance(
        error,
        commands.MissingRequiredArgument
    ):

        await ctx.send(
            "❌ Usage: !config #channel"
        )



@spawn.error
async def spawn_error(ctx, error):

    if isinstance(
        error,
        commands.MissingPermissions
    ):

        await ctx.send(
            "❌ Only admins can spawn cards."
        )



# =========================
# RUN BOT
# =========================

import os

bot.run(os.getenv("TOKEN")