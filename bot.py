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

    keyboard.append([InlineKeyboardButton("« Kembali ke Menu Utama", callback_data=CB_START)])
    return InlineKeyboardMarkup(keyboard)

# --- Fungsi-fungsi Pembantu untuk Spotify ---

def escape_markdown(text: str) -> str:
    """Helper untuk escape karakter khusus MarkdownV2."""
    if not text:
        return ""
    escape_chars = r'_*[]()~`>#+-=|{}.!'
    return ''.join(f'\\{char}' if char in escape_chars else char for char in text)

# --- Fungsi Handler Utama ---

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Memulai percakapan dan menampilkan menu utama."""
    user = update.effective_user
    text = (
        f"Halo, {user.mention_html()}! �\n\n"
        "Selamat datang di Spotify Bot. Silakan pilih menu di bawah untuk memulai."
    )
    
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
            text=f"Anda memilih: *{escape_markdown(menu_text)}*\nSilakan pilih salah satu opsi:",
            reply_markup=create_submenu_keyboard(callback_data),
            parse_mode=ParseMode.MARKDOWN_V2
        )
        return next_state
    elif callback_data == CB_BANTUAN:
        await query.edit_message_text(
            text="Bot ini memungkinkan Anda menjelajahi katalog Spotify menggunakan tombol interaktif. Pilih menu untuk memulai.",
            reply_markup=create_main_menu_keyboard()
        )
        return MAIN_MENU

    return MAIN_MENU

async def submenu_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Menangani klik tombol di submenu dan meminta input dari pengguna."""
    query = update.callback_query
    await query.answer()

    if query.data == CB_START:
        return await start(update, context)
    
    context.user_data['action'] = query.data
    
    # Logika untuk fitur yang tidak butuh input
    if query.data == 'album_new':
        await query.edit_message_text("Mencari rilisan baru...")
        try:
            new_releases = sp.new_releases(limit=10)
            message = "✨ *10 Rilisan Album & Single Terbaru*\n\n"
            for i, album in enumerate(new_releases['albums']['items'], 1):
                message += f"{i}\\. {escape_markdown(album['name'])} \\- *{escape_markdown(album['artists'][0]['name'])}*\n"
            await query.edit_message_text(text=message, parse_mode=ParseMode.MARKDOWN_V2, reply_markup=create_submenu_keyboard(CB_ALBUM))
        except Exception as e:
            logging.error(f"Error di album_new: {e}")
            await query.edit_message_text("Gagal mengambil rilisan baru.", reply_markup=create_submenu_keyboard(CB_ALBUM))
        return SUB_MENU_ALBUM
    
    if query.data == 'playlist_featured':
        await query.edit_message_text("Mencari playlist unggulan...")
        try:
            featured = sp.featured_playlists(limit=10)
            message = "🌟 *10 Playlist Unggulan Saat Ini*\n\n"
            for i, playlist in enumerate(featured['playlists']['items'], 1):
                message += f"{i}\\. {escape_markdown(playlist['name'])}\n"
            await query.edit_message_text(text=message, parse_mode=ParseMode.MARKDOWN_V2, reply_markup=create_submenu_keyboard(CB_PLAYLIST))
        except Exception as e:
            logging.error(f"Error di playlist_featured: {e}")
            await query.edit_message_text("Gagal mengambil playlist unggulan.", reply_markup=create_submenu_keyboard(CB_PLAYLIST))
        return SUB_MENU_PLAYLIST

    # Untuk fitur yang butuh input
    prompt_map = {
        "album_tracks": "Ketikkan Nama Album - Nama Artis:",
        "artis_albums": "Ketikkan Nama Artis:",
        "artis_related": "Ketikkan Nama Artis:",
        "playlist_tracks": "Ketikkan Nama Playlist:",
        "default": "Silakan ketikkan pencarian Anda:"
    }
    prompt_text = prompt_map.get(query.data, prompt_map["default"])
    await query.edit_message_text(text=prompt_text)
    
    return AWAIT_INPUT

async def input_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Menerima input teks dari pengguna dan menjalankan fungsi Spotify yang sesuai."""
    user_input = update.message.text
    action = context.user_data.get('action')
    
    if not action:
        await update.message.reply_text("Terjadi kesalahan. Silakan mulai lagi dengan /start.")
        return ConversationHandler.END

    await update.message.reply_text(f"Mencari '{user_input}'...")

    try:
        # --- BLOK PENCARIAN & DETAIL ---
        if action in ['pencarian_lagu', 'lagu_detail']:
            results = sp.search(q=user_input, type='track', limit=1)
            if not results['tracks']['items']:
                await update.message.reply_text(f"Lagu '{user_input}' tidak ditemukan.")
            else:
                track = results['tracks']['items'][0]
                caption = (f"🎶 **Lagu Ditemukan!**\n\n"
                           f"**Judul:** {track['name']}\n"
                           f"**Artis:** {track['artists'][0]['name']}\n"
                           f"**Album:** {track['album']['name']}\n\n"
                           f"[Dengarkan di Spotify]({track['external_urls']['spotify']})")
                await update.message.reply_photo(photo=track['album']['images'][0]['url'], caption=caption, parse_mode=ParseMode.MARKDOWN)

        elif action in ['pencarian_artis', 'artis_detail']:
            results = sp.search(q=user_input, type='artist', limit=1)
            if not results['artists']['items']:
                await update.message.reply_text(f"Artis '{user_input}' tidak ditemukan.")
            else:
                artist = results['artists']['items'][0]
                caption = (f"🎤 **Artis Ditemukan!**\n\n"
                           f"**Nama:** {artist['name']}\n"
                           f"**Genre:** {', '.join(artist['genres']) if artist['genres'] else 'N/A'}\n"
                           f"**Pengikut:** {artist['followers']['total']:,}\n\n"
                           f"[Lihat di Spotify]({artist['external_urls']['spotify']})")
                if artist['images']:
                    await update.message.reply_photo(photo=artist['images'][0]['url'], caption=caption, parse_mode=ParseMode.MARKDOWN)
                else:
                    await update.message.reply_markdown(caption)

        elif action in ['pencarian_album', 'album_detail']:
            results = sp.search(q=user_input, type='album', limit=1)
            if not results['albums']['items']:
                await update.message.reply_text(f"Album '{user_input}' tidak ditemukan.")
            else:
                album = results['albums']['items'][0]
                caption = (f"💿 **Album Ditemukan!**\n\n"
                           f"**Nama:** {album['name']}\n"
                           f"**Artis:** {album['artists'][0]['name']}\n"
                           f"**Total Lagu:** {album['total_tracks']}\n"
                           f"**Rilis:** {album['release_date']}\n\n"
                           f"[Lihat di Spotify]({album['external_urls']['spotify']})")
                if album['images']:
                    await update.message.reply_photo(photo=album['images'][0]['url'], caption=caption, parse_mode=ParseMode.MARKDOWN)
                else:
                    await update.message.reply_markdown(caption)

        elif action in ['pencarian_playlist', 'playlist_detail']:
            results = sp.search(q=user_input, type='playlist', limit=1)
            if not results['playlists']['items']:
                await update.message.reply_text(f"Playlist '{user_input}' tidak ditemukan.")
            else:
                playlist = results['playlists']['items'][0]
                caption = (f"🎶 **Playlist Ditemukan!**\n\n"
                           f"**Nama:** {playlist['name']}\n"
                           f"**Pemilik:** {playlist['owner']['display_name']}\n"
                           f"**Deskripsi:** {playlist['description'] or 'Tidak ada deskripsi'}\n\n"
                           f"[Lihat di Spotify]({playlist['external_urls']['spotify']})")
                if playlist['images']:
                    await update.message.reply_photo(photo=playlist['images'][0]['url'], caption=caption, parse_mode=ParseMode.MARKDOWN)
                else:
                    await update.message.reply_markdown(caption)

        # --- BLOK FITUR ARTIS ---
        elif action == 'artis_top_tracks':
            results = sp.search(q=user_input, type='artist', limit=1)
            if not results['artists']['items']:
                await update.message.reply_text(f"Artis '{user_input}' tidak ditemukan.")
            else:
                artist = results['artists']['items'][0]
                top_tracks = sp.artist_top_tracks(artist['id'])
                message = f"🔝 *5 Lagu Terpopuler dari* **{escape_markdown(artist['name'])}**\n\n"
                for i, track in enumerate(top_tracks['tracks'][:5], 1):
                    message += f"{i}\\. {escape_markdown(track['name'])}\n"
                await update.message.reply_markdown_v2(message)

        elif action == 'artis_albums':
            results = sp.search(q=user_input, type='artist', limit=1)
            if not results['artists']['items']:
                await update.message.reply_text(f"Artis '{user_input}' tidak ditemukan.")
            else:
                artist = results['artists']['items'][0]
                albums = sp.artist_albums(artist['id'], album_type='album', limit=10)
                message = f"💿 *Album dari* **{escape_markdown(artist['name'])}**\n\n"
                for i, album in enumerate(albums['items'], 1):
                    message += f"{i}\\. {escape_markdown(album['name'])}\n"
                await update.message.reply_markdown_v2(message)

        elif action == 'artis_related':
            results = sp.search(q=user_input, type='artist', limit=1)
            if not results['artists']['items']:
                await update.message.reply_text(f"Artis '{user_input}' tidak ditemukan.")
            else:
                artist = results['artists']['items'][0]
                related = sp.artist_related_artists(artist['id'])
                message = f"🎤 *Artis Terkait dengan* **{escape_markdown(artist['name'])}**\n\n"
                for i, rel_artist in enumerate(related['artists'][:5], 1):
                    message += f"{i}\\. {escape_markdown(rel_artist['name'])}\n"
                await update.message.reply_markdown_v2(message)

        # --- BLOK FITUR LAINNYA ---
        elif action == 'rekomen_lagu':
            results = sp.search(q=user_input, type='track', limit=1)
            if not results['tracks']['items']:
                await update.message.reply_text(f"Lagu '{user_input}' tidak ditemukan.")
            else:
                track_id = results['tracks']['items'][0]['id']
                recs = sp.recommendations(seed_tracks=[track_id], limit=5)
                message = f"💡 *Rekomendasi berdasarkan* **{escape_markdown(user_input)}**\n\n"
                for i, track in enumerate(recs['tracks'], 1):
                    message += f"{i}\\. {escape_markdown(track['name'])} \\- *{escape_markdown(track['artists'][0]['name'])}*\n"
                await update.message.reply_markdown_v2(message)

    except Exception as e:
        logging.error(f"Error di input_handler (aksi: {action}): {e}")
        await update.message.reply_text("Oops, terjadi kesalahan saat memproses permintaan Anda.")

    # Setelah selesai, tampilkan kembali menu utama
    await update.message.reply_text(
        "Silakan pilih aksi selanjutnya dari menu di bawah:",
        reply_markup=create_main_menu_keyboard()
    )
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
            SUB_MENU_PENCARIAN: [CallbackQueryHandler(submenu_handler)],
            SUB_MENU_ALBUM: [CallbackQueryHandler(submenu_handler)],
            SUB_MENU_ARTIS: [CallbackQueryHandler(submenu_handler)],
            SUB_MENU_LAGU: [CallbackQueryHandler(submenu_handler)],
            SUB_MENU_PLAYLIST: [CallbackQueryHandler(submenu_handler)],
            SUB_MENU_REKOMENDASI: [CallbackQueryHandler(submenu_handler)],
            AWAIT_INPUT: [MessageHandler(filters.TEXT & ~filters.COMMAND, input_handler)],
        },
        fallbacks=[CommandHandler('cancel', cancel), CommandHandler('start', start)],
    )

    application.add_handler(conv_handler)

    logging.info("Bot dengan UI Tombol sedang berjalan...")
    application.run_polling()

if __name__ == '__main__':
    main()
