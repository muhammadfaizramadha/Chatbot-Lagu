# bot.py
import os
import logging
from dotenv import load_dotenv

import spotipy
from spotipy.oauth2 import SpotifyClientCredentials

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.constants import ParseMode
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ConversationHandler,
    MessageHandler,
    filters,
    ContextTypes,
)

# --- Konfigurasi Awal ---
load_dotenv()
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

# --- Ambil Kredensial ---
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
SPOTIPY_CLIENT_ID = os.getenv("SPOTIPY_CLIENT_ID")
SPOTIPY_CLIENT_SECRET = os.getenv("SPOTIPY_CLIENT_SECRET")

if not all([TELEGRAM_TOKEN, SPOTIPY_CLIENT_ID, SPOTIPY_CLIENT_SECRET]):
    logging.error("FATAL: Pastikan semua variabel kredensial sudah diisi di file .env")
    exit()

# --- Inisialisasi Spotify ---
try:
    auth_manager = SpotifyClientCredentials(client_id=SPOTIPY_CLIENT_ID, client_secret=SPOTIPY_CLIENT_SECRET)
    sp = spotipy.Spotify(auth_manager=auth_manager)
    logging.info("Koneksi ke Spotify API berhasil.")
except Exception as e:
    logging.error(f"Gagal terhubung ke Spotify API: {e}")
    sp = None

# --- Tahapan State untuk ConversationHandler ---
(MAIN_MENU, SUB_MENU_PENCARIAN, SUB_MENU_ALBUM, SUB_MENU_ARTIS, SUB_MENU_LAGU, 
 SUB_MENU_PLAYLIST, SUB_MENU_REKOMENDASI, AWAIT_INPUT) = range(8)

# --- String Callback Data untuk Tombol ---
# Ini membantu kita mengidentifikasi tombol mana yang diklik
CB_START = "start_menu"
CB_PENCARIAN = "pencarian_menu"
CB_ALBUM = "album_menu"
CB_ARTIS = "artis_menu"
CB_LAGU = "lagu_menu"
CB_PLAYLIST = "playlist_menu"
CB_REKOMENDASI = "rekomendasi_menu"
CB_BANTUAN = "bantuan_menu"

# --- Fungsi untuk Membuat Keyboard (Menu Tombol) ---

def create_main_menu_keyboard() -> InlineKeyboardMarkup:
    """Membuat keyboard untuk menu utama."""
    keyboard = [
        [InlineKeyboardButton("🚀 Mulai", callback_data=CB_START)],
        [
            InlineKeyboardButton("🔍 Pencarian", callback_data=CB_PENCARIAN),
            InlineKeyboardButton("💿 Album", callback_data=CB_ALBUM),
        ],
        [
            InlineKeyboardButton("🎤 Artis", callback_data=CB_ARTIS),
            InlineKeyboardButton("🎵 Lagu", callback_data=CB_LAGU),
        ],
        [
            InlineKeyboardButton("🎶 Playlist", callback_data=CB_PLAYLIST),
            InlineKeyboardButton("💡 Rekomendasi", callback_data=CB_REKOMENDASI),
        ],
        [InlineKeyboardButton("❓ Bantuan", callback_data=CB_BANTUAN)],
    ]
    return InlineKeyboardMarkup(keyboard)

def create_submenu_keyboard(menu_type: str) -> InlineKeyboardMarkup:
    """Membuat keyboard untuk berbagai submenu."""
    keyboard = []
    if menu_type == CB_PENCARIAN:
        keyboard = [
            [InlineKeyboardButton("Cari Lagu", callback_data="pencarian_lagu")],
            [InlineKeyboardButton("Cari Artis", callback_data="pencarian_artis")],
            [InlineKeyboardButton("Cari Album", callback_data="pencarian_album")],
            [InlineKeyboardButton("Cari Playlist", callback_data="pencarian_playlist")],
        ]
    elif menu_type == CB_ALBUM:
        keyboard = [
            [InlineKeyboardButton("Detail Album", callback_data="album_detail")],
            [InlineKeyboardButton("Lagu di Album", callback_data="album_tracks")],
            [InlineKeyboardButton("Rilisan Baru", callback_data="album_new")],
        ]
    elif menu_type == CB_ARTIS:
        keyboard = [
            [InlineKeyboardButton("Detail Artis", callback_data="artis_detail")],
            [InlineKeyboardButton("Album Artis", callback_data="artis_albums")],
            [InlineKeyboardButton("Lagu Terpopuler", callback_data="artis_top_tracks")],
            [InlineKeyboardButton("Artis Terkait", callback_data="artis_related")],
        ]
    elif menu_type == CB_LAGU:
        keyboard = [
            [InlineKeyboardButton("Detail Lagu", callback_data="lagu_detail")],
        ]
    elif menu_type == CB_PLAYLIST:
        keyboard = [
            [InlineKeyboardButton("Detail Playlist Publik", callback_data="playlist_detail")],
            [InlineKeyboardButton("Lagu di Playlist", callback_data="playlist_tracks")],
            [InlineKeyboardButton("Playlist Unggulan", callback_data="playlist_featured")],
        ]
    elif menu_type == CB_REKOMENDASI:
        keyboard = [
            [InlineKeyboardButton("Rekomendasi Berdasarkan Lagu", callback_data="rekomen_lagu")],
        ]

    # Tambahkan tombol "Kembali" ke semua submenu
    keyboard.append([InlineKeyboardButton("« Kembali ke Menu Utama", callback_data=CB_START)])
    return InlineKeyboardMarkup(keyboard)

# --- Fungsi Handler Utama ---

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Memulai percakapan dan menampilkan menu utama."""
    user = update.effective_user
    text = (
        f"Halo, {user.mention_html()}! 👋\n\n"
        "Selamat datang di Spotify Bot. Silakan pilih menu di bawah untuk memulai."
    )
    
    # Jika dipanggil dari CallbackQuery (klik tombol), edit pesan yang ada.
    # Jika dipanggil dari Command (/start), kirim pesan baru.
    if update.callback_query:
        query = update.callback_query
        await query.answer()
        await query.edit_message_text(text=text, reply_markup=create_main_menu_keyboard(), parse_mode=ParseMode.HTML)
    else:
        await update.message.reply_html(text, reply_markup=create_main_menu_keyboard())
        
    return MAIN_MENU

async def main_menu_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Menangani klik tombol di menu utama dan menampilkan submenu yang sesuai."""
    query = update.callback_query
    await query.answer()
    
    # Tentukan submenu mana yang akan ditampilkan berdasarkan data callback
    callback_data = query.data
    
    menu_map = {
        CB_PENCARIAN: ("🔍 Menu Pencarian", SUB_MENU_PENCARIAN),
        CB_ALBUM: ("💿 Menu Album", SUB_MENU_ALBUM),
        CB_ARTIS: ("🎤 Menu Artis", SUB_MENU_ARTIS),
        CB_LAGU: ("🎵 Menu Lagu", SUB_MENU_LAGU),
        CB_PLAYLIST: ("🎶 Menu Playlist", SUB_MENU_PLAYLIST),
        CB_REKOMENDASI: ("💡 Menu Rekomendasi", SUB_MENU_REKOMENDASI),
    }

    if callback_data in menu_map:
        menu_text, next_state = menu_map[callback_data]
        await query.edit_message_text(
            text=f"Anda memilih: *{menu_text}*\nSilakan pilih salah satu opsi:",
            reply_markup=create_submenu_keyboard(callback_data),
            parse_mode=ParseMode.MARKDOWN_V2
        )
        return next_state
    elif callback_data == CB_BANTUAN:
        await query.edit_message_text(
            text="Ini adalah menu bantuan. Fungsi ini sama dengan menu Start.",
            reply_markup=create_main_menu_keyboard()
        )
        return MAIN_MENU

    return MAIN_MENU

async def submenu_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Menangani klik tombol di submenu dan meminta input dari pengguna."""
    query = update.callback_query
    await query.answer()
    
    # Simpan aksi yang dipilih pengguna untuk digunakan nanti
    context.user_data['action'] = query.data
    
    # Logika untuk fitur yang tidak butuh input (seperti Rilisan Baru)
    if query.data == 'album_new':
        await query.edit_message_text("Mencari rilisan baru...")
        try:
            new_releases = sp.new_releases(limit=10)
            message = "✨ **10 Rilisan Album & Single Terbaru**\n\n"
            for i, album in enumerate(new_releases['albums']['items'], 1):
                message += f"{i}. {album['name']} - *{album['artists'][0]['name']}*\n"
            await query.edit_message_text(text=message, parse_mode=ParseMode.MARKDOWN_V2, reply_markup=create_submenu_keyboard(CB_ALBUM))
        except Exception as e:
            logging.error(f"Error di album_new: {e}")
            await query.edit_message_text("Gagal mengambil rilisan baru.", reply_markup=create_submenu_keyboard(CB_ALBUM))
        return SUB_MENU_ALBUM # Tetap di submenu album
    
    # Untuk fitur yang butuh input
    prompt_text = "Silakan ketikkan pencarian Anda:"
    await query.edit_message_text(text=prompt_text)
    
    return AWAIT_INPUT

async def input_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Menerima input teks dari pengguna dan menjalankan fungsi Spotify yang sesuai."""
    user_input = update.message.text
    action = context.user_data.get('action')
    
    if not action:
        await update.message.reply_text("Terjadi kesalahan. Silakan mulai lagi dengan /start.")
        return ConversationHandler.END

    await update.message.reply_text(f"Mencari '{user_input}' untuk aksi '{action}'...")

    # Di sini Anda akan menambahkan logika untuk setiap aksi
    # Contoh untuk 'pencarian_lagu'
    if action == 'pencarian_lagu':
        try:
            results = sp.search(q=user_input, type='track', limit=1)
            if not results['tracks']['items']:
                await update.message.reply_text(f"Lagu '{user_input}' tidak ditemukan.")
            else:
                track = results['tracks']['items'][0]
                caption = (
                    f"🎶 **Lagu Ditemukan!**\n\n"
                    f"**Judul:** {track['name']}\n"
                    f"**Artis:** {track['artists'][0]['name']}\n"
                    f"**Album:** {track['album']['name']}\n\n"
                    f"[Dengarkan di Spotify]({track['external_urls']['spotify']})"
                )
                await update.message.reply_photo(
                    photo=track['album']['images'][0]['url'],
                    caption=caption,
                    parse_mode=ParseMode.MARKDOWN
                )
        except Exception as e:
            logging.error(f"Error di input_handler (pencarian_lagu): {e}")
            await update.message.reply_text("Oops, terjadi kesalahan saat mencari lagu.")

    # --- TAMBAHKAN LOGIKA UNTUK AKSI LAIN DI SINI ---
    # Contoh: if action == 'artis_top_tracks': ...
    # Anda bisa menyalin logika dari skrip sebelumnya dan menempatkannya di sini
    # dalam blok if/elif yang sesuai.
    
    # Setelah selesai, kembalikan pengguna ke menu utama
    await start(update, context)
    return MAIN_MENU

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Membatalkan percakapan."""
    await update.message.reply_text("Aksi dibatalkan. Kirim /start untuk memulai lagi.")
    return ConversationHandler.END

def main() -> None:
    """Fungsi utama untuk menjalankan bot."""
    application = Application.builder().token(TELEGRAM_TOKEN).build()

    conv_handler = ConversationHandler(
        entry_points=[CommandHandler('start', start)],
        states={
            MAIN_MENU: [
                CallbackQueryHandler(main_menu_handler, pattern=f"^(?!{CB_START}$).*"),
                CallbackQueryHandler(start, pattern=f"^{CB_START}$")
            ],
            # Gabungkan semua handler submenu ke satu fungsi untuk simplisitas
            SUB_MENU_PENCARIAN: [CallbackQueryHandler(submenu_handler)],
            SUB_MENU_ALBUM: [CallbackQueryHandler(submenu_handler)],
            SUB_MENU_ARTIS: [CallbackQueryHandler(submenu_handler)],
            SUB_MENU_LAGU: [CallbackQueryHandler(submenu_handler)],
            SUB_MENU_PLAYLIST: [CallbackQueryHandler(submenu_handler)],
            SUB_MENU_REKOMENDASI: [CallbackQueryHandler(submenu_handler)],
            # State untuk menunggu input teks
            AWAIT_INPUT: [MessageHandler(filters.TEXT & ~filters.COMMAND, input_handler)],
        },
        fallbacks=[CommandHandler('cancel', cancel), CommandHandler('start', start)],
    )

    application.add_handler(conv_handler)

    logging.info("Bot dengan UI Tombol sedang berjalan...")
    application.run_polling()

if __name__ == '__main__':
    main()
