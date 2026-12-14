
import os
import random
import sqlite3
from datetime import datetime

import discord
from discord.ext import commands
from discord import app_commands


# ==========================================
# KONFIGURASI DAN FILE ENV
# ==========================================

def load_env_file(filename=".env"):
    """Membaca file .env tanpa library tambahan."""
    env_path = os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        filename
    )

    if not os.path.isfile(env_path):
        return

    with open(env_path, "r", encoding="utf-8") as env_file:
        for raw_line in env_file:
            line = raw_line.strip()

            if not line or line.startswith("#") or "=" not in line:
                continue

            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip().strip('"').strip("'")

            if key:
                os.environ.setdefault(key, value)


load_env_file()

TOKEN = os.getenv("DISCORD_TOKEN")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE = os.path.join(BASE_DIR, "quizbot.db")

intents = discord.Intents.default()

bot = commands.Bot(
    command_prefix="!",
    intents=intents
)


# ==========================================
# DATABASE
# ==========================================

def init_db():
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS players (
                user_id TEXT PRIMARY KEY,
                username TEXT,
                total_score INTEGER DEFAULT 0,
                total_quizzes INTEGER DEFAULT 0,
                total_correct INTEGER DEFAULT 0
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS quiz_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT,
                username TEXT,
                category TEXT,
                correct_answers INTEGER,
                total_questions INTEGER,
                points INTEGER,
                played_at TEXT
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS survival_stats (
                user_id TEXT PRIMARY KEY,
                username TEXT,
                best_score INTEGER DEFAULT 0,
                total_plays INTEGER DEFAULT 0
            )
        """)

        conn.commit()


def save_result(user_id, username, category, correct, total):
    points = correct * 10

    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO players (
                user_id, username, total_score,
                total_quizzes, total_correct
            )
            VALUES (?, ?, ?, 1, ?)

            ON CONFLICT(user_id) DO UPDATE SET
                username = excluded.username,
                total_score = total_score + excluded.total_score,
                total_quizzes = total_quizzes + 1,
                total_correct = total_correct + excluded.total_correct
        """, (user_id, username, points, correct))

        cursor.execute("""
            INSERT INTO quiz_history (
                user_id, username, category,
                correct_answers, total_questions,
                points, played_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            user_id,
            username,
            category,
            correct,
            total,
            points,
            datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        ))

        conn.commit()


def save_survival(user_id, username, score):
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO survival_stats (
                user_id, username, best_score, total_plays
            )
            VALUES (?, ?, ?, 1)

            ON CONFLICT(user_id) DO UPDATE SET
                username = excluded.username,
                best_score = MAX(best_score, excluded.best_score),
                total_plays = total_plays + 1
        """, (user_id, username, score))

        conn.commit()


def get_score(user_id):
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()

        cursor.execute("""
            SELECT total_score, total_quizzes, total_correct
            FROM players
            WHERE user_id = ?
        """, (user_id,))

        return cursor.fetchone()


def get_leaderboard():
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()

        cursor.execute("""
            SELECT username, total_score, total_quizzes
            FROM players
            ORDER BY total_score DESC
            LIMIT 10
        """)

        return cursor.fetchall()


def get_history(user_id):
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()

        cursor.execute("""
            SELECT category, correct_answers,
                   total_questions, points, played_at
            FROM quiz_history
            WHERE user_id = ?
            ORDER BY id DESC
            LIMIT 10
        """, (user_id,))

        return cursor.fetchall()


def get_survival_stats(user_id):
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()

        cursor.execute("""
            SELECT best_score, total_plays
            FROM survival_stats
            WHERE user_id = ?
        """, (user_id,))

        return cursor.fetchone()


def get_survival_leaderboard():
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()

        cursor.execute("""
            SELECT username, best_score, total_plays
            FROM survival_stats
            ORDER BY best_score DESC
            LIMIT 10
        """)

        return cursor.fetchall()


# ==========================================
# BANK SOAL
# ==========================================

QUIZZES = {
    "Pengetahuan Umum": [
        {
            "question": "Ibu kota negara Jepang adalah?",
            "options": ["Seoul", "Tokyo", "Beijing", "Bangkok"],
            "answer": 1
        },
        {
            "question": "Planet terbesar dalam tata surya adalah?",
            "options": ["Mars", "Bumi", "Jupiter", "Saturnus"],
            "answer": 2
        },
        {
            "question": "Benua terbesar di dunia adalah?",
            "options": ["Afrika", "Asia", "Eropa", "Australia"],
            "answer": 1
        },
        {
            "question": "Siapa presiden pertama Indonesia?",
            "options": [
                "Soeharto", "Soekarno",
                "B.J. Habibie", "Megawati"
            ],
            "answer": 1
        },
        {
            "question": "Lambang negara Indonesia adalah?",
            "options": [
                "Harimau", "Garuda Pancasila",
                "Elang Jawa", "Merpati"
            ],
            "answer": 1
        }
    ],

    "Matematika": [
        {
            "question": "Hasil dari 12 × 8 adalah?",
            "options": ["86", "92", "96", "108"],
            "answer": 2
        },
        {
            "question": "Hasil dari 144 ÷ 12 adalah?",
            "options": ["10", "11", "12", "14"],
            "answer": 2
        },
        {
            "question": "Akar kuadrat dari 225 adalah?",
            "options": ["12", "13", "15", "18"],
            "answer": 2
        },
        {
            "question": "Hasil dari 25% × 200 adalah?",
            "options": ["25", "40", "50", "75"],
            "answer": 2
        },
        {
            "question": "Hasil dari 2³ + 4 adalah?",
            "options": ["8", "10", "12", "16"],
            "answer": 2
        }
    ],

    "Sains": [
        {
            "question": "Rumus kimia air adalah?",
            "options": ["CO2", "H2O", "O2", "NaCl"],
            "answer": 1
        },
        {
            "question": "Organ tubuh yang memompa darah adalah?",
            "options": ["Paru-paru", "Ginjal", "Jantung", "Hati"],
            "answer": 2
        },
        {
            "question": "Gas yang dibutuhkan manusia untuk bernapas adalah?",
            "options": [
                "Nitrogen", "Oksigen",
                "Karbon dioksida", "Helium"
            ],
            "answer": 1
        },
        {
            "question": "Pusat tata surya adalah?",
            "options": ["Bumi", "Bulan", "Matahari", "Mars"],
            "answer": 2
        },
        {
            "question": "Satuan gaya dalam SI adalah?",
            "options": ["Joule", "Watt", "Newton", "Pascal"],
            "answer": 2
        }
    ],

    "Teknologi": [
        {
            "question": "Kepanjangan CPU adalah?",
            "options": [
                "Central Processing Unit",
                "Computer Personal Unit",
                "Central Program Utility",
                "Control Processing User"
            ],
            "answer": 0
        },
        {
            "question": "Bahasa pemrograman dengan ekstensi .py adalah?",
            "options": ["Java", "Python", "C++", "PHP"],
            "answer": 1
        },
        {
            "question": "HTML digunakan untuk?",
            "options": [
                "Mengolah database",
                "Membuat struktur halaman web",
                "Mengedit video",
                "Mengelola jaringan"
            ],
            "answer": 1
        },
        {
            "question": "Siapa pengembang Android?",
            "options": ["Apple", "Microsoft", "Google", "Intel"],
            "answer": 2
        },
        {
            "question": "Apa kepanjangan RAM?",
            "options": [
                "Read Access Memory",
                "Random Access Memory",
                "Run Active Memory",
                "Rapid Application Module"
            ],
            "answer": 1
        }
    ]
}


# ==========================================
# QUIZ MODE
# ==========================================

class QuizView(discord.ui.View):

    def __init__(self, user, category, questions):
        super().__init__(timeout=120)

        self.user = user
        self.category = category
        self.questions = questions

        self.current = 0
        self.correct = 0
        self.finished = False
        self.message = None

        self.create_buttons()

    def create_buttons(self):
        self.clear_items()

        question = self.questions[self.current]

        for index, option in enumerate(question["options"]):
            button = discord.ui.Button(
                label=option,
                style=discord.ButtonStyle.primary,
                row=index // 2
            )

            button.callback = self.make_callback(index)
            self.add_item(button)

    def make_callback(self, selected):

        async def callback(interaction):

            if interaction.user.id != self.user.id:
                await interaction.response.send_message(
                    "Kuis ini bukan milikmu!",
                    ephemeral=True
                )
                return

            if self.finished:
                await interaction.response.send_message(
                    "Kuis sudah selesai.",
                    ephemeral=True
                )
                return

            question = self.questions[self.current]

            if selected == question["answer"]:
                self.correct += 1
                result = "✅ Benar! +10 poin."
            else:
                correct_option = question["options"][
                    question["answer"]
                ]
                result = f"❌ Salah! Jawaban benar: **{correct_option}**"

            self.current += 1

            if self.current >= len(self.questions):
                await self.finish_quiz(interaction, result)
                return

            self.create_buttons()

            embed = self.make_embed(result)

            await interaction.response.edit_message(
                embed=embed,
                view=self
            )

        return callback

    def make_embed(self, result=None):
        question = self.questions[self.current]

        embed = discord.Embed(
            title=f"🧠 QuizBot Pro | {self.category}",
            description=question["question"],
            color=discord.Color.blurple()
        )

        embed.add_field(
            name="Progres",
            value=f"{self.current + 1}/{len(self.questions)}",
            inline=True
        )

        embed.add_field(
            name="Jawaban benar",
            value=str(self.correct),
            inline=True
        )

        embed.add_field(
            name="Skor sementara",
            value=f"{self.correct * 10} poin",
            inline=True
        )

        if result:
            embed.add_field(
                name="Hasil sebelumnya",
                value=result,
                inline=False
            )

        embed.set_footer(
            text="Jawab sebelum waktu permainan habis!"
        )

        return embed

    async def finish_quiz(self, interaction, result=None):
        if self.finished:
            return

        self.finished = True
        self.stop()

        points = self.correct * 10

        save_result(
            str(self.user.id),
            self.user.name,
            self.category,
            self.correct,
            len(self.questions)
        )

        embed = discord.Embed(
            title="🏆 Kuis Selesai!",
            description="Terima kasih sudah bermain!",
            color=discord.Color.green()
        )

        embed.add_field(
            name="Kategori",
            value=self.category,
            inline=True
        )

        embed.add_field(
            name="Jawaban benar",
            value=f"{self.correct}/{len(self.questions)}",
            inline=True
        )

        embed.add_field(
            name="Total poin",
            value=f"+{points}",
            inline=True
        )

        if result:
            embed.add_field(
                name="Jawaban terakhir",
                value=result,
                inline=False
            )

        await interaction.response.edit_message(
            embed=embed,
            view=None
        )

    async def on_timeout(self):
        if self.finished:
            return

        self.finished = True
        self.stop()

        if self.message:
            for item in self.children:
                item.disabled = True

            try:
                await self.message.edit(
                    content="⏰ Waktu kuis habis! Skor tidak disimpan.",
                    view=self
                )
            except discord.HTTPException:
                pass


# ==========================================
# SURVIVAL MODE - 3 NYAWA
# ==========================================

class SurvivalView(discord.ui.View):

    def __init__(self, user):
        super().__init__(timeout=120)

        self.user = user
        self.lives = 3
        self.score = 0
        self.answered = 0
        self.finished = False
        self.message = None

        self.question_pool = []
        self.current_question = None
        self.last_result = None

        self.next_question()

    def next_question(self):

        if not self.question_pool:
            self.question_pool = []

            for category, questions in QUIZZES.items():
                for question in questions:
                    self.question_pool.append({
                        **question,
                        "category": category
                    })

            random.shuffle(self.question_pool)

        self.current_question = self.question_pool.pop()

        self.clear_items()

        for index, option in enumerate(
            self.current_question["options"]
        ):
            button = discord.ui.Button(
                label=option,
                style=discord.ButtonStyle.primary,
                row=index // 2
            )

            button.callback = self.make_callback(index)
            self.add_item(button)

    def make_embed(self):

        question = self.current_question

        embed = discord.Embed(
            title="❤️ QUIZBOT PRO | SURVIVAL MODE",
            description=question["question"],
            color=discord.Color.red()
        )

        embed.add_field(
            name="Nyawa",
            value="❤️ " * self.lives,
            inline=True
        )

        embed.add_field(
            name="Skor",
            value=f"🏆 {self.score}",
            inline=True
        )

        embed.add_field(
            name="Soal dijawab",
            value=str(self.answered),
            inline=True
        )

        embed.add_field(
            name="Kategori",
            value=question["category"],
            inline=False
        )

        if self.last_result:
            embed.add_field(
                name="Hasil sebelumnya",
                value=self.last_result,
                inline=False
            )

        embed.set_footer(
            text="Jawaban salah mengurangi 1 nyawa!"
        )

        return embed

    def make_callback(self, selected):

        async def callback(interaction):

            if interaction.user.id != self.user.id:
                await interaction.response.send_message(
                    "Ini bukan permainan Survival milikmu!",
                    ephemeral=True
                )
                return

            if self.finished:
                await interaction.response.send_message(
                    "Permainan sudah berakhir.",
                    ephemeral=True
                )
                return

            question = self.current_question
            self.answered += 1

            if selected == question["answer"]:
                self.score += 10
                self.last_result = "✅ Benar! +10 poin."

            else:
                self.lives -= 1

                correct_option = question["options"][
                    question["answer"]
                ]

                self.last_result = (
                    f"❌ Salah! Jawaban benar: **{correct_option}**"
                )

            if self.lives <= 0:
                await self.finish_game(interaction)
                return

            self.next_question()

            await interaction.response.edit_message(
                embed=self.make_embed(),
                view=self
            )

        return callback

    async def finish_game(self, interaction=None):

        if self.finished:
            return

        self.finished = True
        self.stop()

        save_survival(
            str(self.user.id),
            self.user.name,
            self.score
        )

        for item in self.children:
            item.disabled = True

        embed = discord.Embed(
            title="💀 SURVIVAL GAME OVER",
            description="Permainan Survival telah berakhir!",
            color=discord.Color.dark_red()
        )

        embed.add_field(
            name="Pemain",
            value=self.user.name,
            inline=True
        )

        embed.add_field(
            name="Skor akhir",
            value=f"🏆 {self.score} poin",
            inline=True
        )

        embed.add_field(
            name="Soal dijawab",
            value=str(self.answered),
            inline=True
        )

        embed.add_field(
            name="Nyawa tersisa",
            value="0 ❤️",
            inline=True
        )

        embed.set_footer(
            text="Gunakan /survival untuk bermain lagi!"
        )

        if interaction:
            await interaction.response.edit_message(
                embed=embed,
                view=self
            )

        elif self.message:
            try:
                await self.message.edit(
                    embed=embed,
                    view=self
                )
            except discord.HTTPException:
                pass

    async def on_timeout(self):
        if not self.finished:
            await self.finish_game()


# ==========================================
# COMMAND: KUIS
# ==========================================

@bot.tree.command(
    name="kuis",
    description="Mulai kuis berdasarkan kategori."
)
@app_commands.describe(
    kategori="Pilih kategori kuis"
)
@app_commands.choices(
    kategori=[
        app_commands.Choice(
            name="Pengetahuan Umum",
            value="Pengetahuan Umum"
        ),
        app_commands.Choice(
            name="Matematika",
            value="Matematika"
        ),
        app_commands.Choice(
            name="Sains",
            value="Sains"
        ),
        app_commands.Choice(
            name="Teknologi",
            value="Teknologi"
        )
    ]
)
async def kuis(
    interaction: discord.Interaction,
    kategori: app_commands.Choice[str]
):

    questions = random.sample(
        QUIZZES[kategori.value],
        len(QUIZZES[kategori.value])
    )

    view = QuizView(
        interaction.user,
        kategori.value,
        questions
    )

    await interaction.response.send_message(
        embed=view.make_embed(),
        view=view
    )

    view.message = await interaction.original_response()


# ==========================================
# COMMAND: SURVIVAL
# ==========================================

@bot.tree.command(
    name="survival",
    description="Mulai Survival Mode dengan 3 nyawa!"
)
async def survival(interaction: discord.Interaction):

    view = SurvivalView(interaction.user)

    await interaction.response.send_message(
        embed=view.make_embed(),
        view=view
    )

    view.message = await interaction.original_response()


# ==========================================
# COMMAND: SKOR
# ==========================================

@bot.tree.command(
    name="skor",
    description="Lihat total skor kuis kamu."
)
async def skor(interaction: discord.Interaction):

    data = get_score(str(interaction.user.id))

    if data is None:
        await interaction.response.send_message(
            "Kamu belum memiliki skor. Mulai dengan /kuis!",
            ephemeral=True
        )
        return

    total_score, total_quizzes, total_correct = data

    embed = discord.Embed(
        title=f"📊 Statistik {interaction.user.name}",
        color=discord.Color.blue()
    )

    embed.add_field(
        name="Total skor",
        value=f"{total_score} poin",
        inline=True
    )

    embed.add_field(
        name="Total kuis",
        value=str(total_quizzes),
        inline=True
    )

    embed.add_field(
        name="Jawaban benar",
        value=str(total_correct),
        inline=True
    )

    await interaction.response.send_message(embed=embed)


# ==========================================
# COMMAND: LEADERBOARD KUIS
# ==========================================

@bot.tree.command(
    name="leaderboard",
    description="Lihat 10 pemain dengan skor kuis tertinggi."
)
async def leaderboard(interaction: discord.Interaction):

    data = get_leaderboard()

    if not data:
        await interaction.response.send_message(
            "Belum ada pemain di leaderboard."
        )
        return

    embed = discord.Embed(
        title="🏆 QUIZ LEADERBOARD",
        color=discord.Color.gold()
    )

    medals = ["🥇", "🥈", "🥉"]

    for index, player in enumerate(data):
        username, score, quizzes = player

        rank = (
            medals[index]
            if index < 3
            else f"**{index + 1}.**"
        )

        embed.add_field(
            name=f"{rank} {username}",
            value=f"Skor: **{score}** | Kuis: {quizzes}",
            inline=False
        )

    await interaction.response.send_message(embed=embed)


# ==========================================
# COMMAND: RIWAYAT
# ==========================================

@bot.tree.command(
    name="riwayat",
    description="Lihat 10 riwayat kuis terakhir."
)
async def riwayat(interaction: discord.Interaction):

    data = get_history(str(interaction.user.id))

    if not data:
        await interaction.response.send_message(
            "Kamu belum memiliki riwayat kuis.",
            ephemeral=True
        )
        return

    embed = discord.Embed(
        title=f"📚 Riwayat {interaction.user.name}",
        color=discord.Color.purple()
    )

    for index, item in enumerate(data, start=1):
        category, correct, total, points, played_at = item

        embed.add_field(
            name=f"{index}. {category}",
            value=(
                f"Benar: {correct}/{total}\n"
                f"Poin: {points}\n"
                f"Tanggal: {played_at}"
            ),
            inline=False
        )

    await interaction.response.send_message(embed=embed)


# ==========================================
# COMMAND: SURVIVAL STATS
# ==========================================

@bot.tree.command(
    name="survivalstats",
    description="Lihat statistik Survival kamu."
)
async def survivalstats(interaction: discord.Interaction):

    data = get_survival_stats(str(interaction.user.id))

    if not data:
        await interaction.response.send_message(
            "Kamu belum pernah bermain Survival Mode.",
            ephemeral=True
        )
        return

    best_score, total_plays = data

    embed = discord.Embed(
        title="❤️ SURVIVAL STATISTICS",
        color=discord.Color.red()
    )

    embed.add_field(
        name="Skor terbaik",
        value=f"🏆 {best_score} poin",
        inline=True
    )

    embed.add_field(
        name="Total permainan",
        value=str(total_plays),
        inline=True
    )

    await interaction.response.send_message(embed=embed)


# ==========================================
# COMMAND: SURVIVAL LEADERBOARD
# ==========================================

@bot.tree.command(
    name="survivaltop",
    description="Lihat 10 pemain Survival terbaik."
)
async def survivaltop(interaction: discord.Interaction):

    data = get_survival_leaderboard()

    if not data:
        await interaction.response.send_message(
            "Belum ada pemain Survival."
        )
        return

    embed = discord.Embed(
        title="❤️ SURVIVAL LEADERBOARD",
        color=discord.Color.red()
    )

    medals = ["🥇", "🥈", "🥉"]

    for index, player in enumerate(data):
        username, score, plays = player

        rank = (
            medals[index]
            if index < 3
            else f"**{index + 1}.**"
        )

        embed.add_field(
            name=f"{rank} {username}",
            value=f"Skor terbaik: **{score}** | Permainan: {plays}",
            inline=False
        )

    await interaction.response.send_message(embed=embed)


# ==========================================
# COMMAND: BANTUAN
# ==========================================

@bot.tree.command(
    name="bantuan",
    description="Lihat semua perintah QuizBot Pro."
)
async def bantuan(interaction: discord.Interaction):

    embed = discord.Embed(
        title="🤖 QUIZBOT PRO",
        description="Daftar perintah bot:",
        color=discord.Color.blurple()
    )

    commands_list = [
        ("/kuis", "Mulai kuis berdasarkan kategori."),
        ("/survival", "Mulai Survival Mode dengan 3 nyawa."),
        ("/skor", "Lihat total skor kuis."),
        ("/leaderboard", "Leaderboard kuis."),
        ("/riwayat", "Riwayat kuis terakhir."),
        ("/survivalstats", "Statistik Survival."),
        ("/survivaltop", "Leaderboard Survival."),
        ("/bantuan", "Daftar perintah bot.")
    ]

    for command_name, description in commands_list:
        embed.add_field(
            name=command_name,
            value=description,
            inline=False
        )

    embed.set_footer(
        text="QuizBot Pro | Have fun learning!"
    )

    await interaction.response.send_message(embed=embed)


# ==========================================
# BOT READY
# ==========================================

@bot.event
async def on_ready():

    print("=" * 45)
    print(f"Bot aktif: {bot.user}")
    print(f"Bot ID: {bot.user.id}")
    print("=" * 45)

    try:
        synced = await bot.tree.sync()
        print(f"Berhasil sync {len(synced)} slash commands.")

    except Exception as error:
        print(f"Gagal sync command: {error}")


# ==========================================
# MENJALANKAN BOT
# ==========================================

if __name__ == "__main__":

    if not TOKEN:
        raise ValueError(
            "DISCORD_TOKEN belum diatur di file .env"
        )

    init_db()

    print("Database berhasil diinisialisasi.")
    print("Lokasi database:", os.path.abspath(DATABASE))

   
    bot.run(TOKEN)