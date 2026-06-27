import tkinter as tk
from tkinter import ttk, messagebox
import firebase_admin
from firebase_admin import credentials, db
from datetime import datetime

# ==========================================
# 1. INISIALISASI FIREBASE REALTIME DATABASE
# ==========================================
try:
    cred = credentials.Certificate("kredensial.json")
    firebase_admin.initialize_app(cred, {
        'databaseURL': 'https://kitchen-e12bd-default-rtdb.asia-southeast1.firebasedatabase.app/'
    })
    FIREBASE_READY = True
except Exception as e:
    FIREBASE_READY = False
    print(f"Peringatan: Gagal terhubung ke Firebase. Error: {e}")

# ==========================================
# 2. LOGIKA APLIKASI (GUI & QUEUE)
# ==========================================
class RestoranKDS(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Kitchen Display System - Antrean Restoran")

        lebar_awal, tinggi_awal = 800, 600
        self.minsize(600, 450)
        self.center_window(lebar_awal, tinggi_awal)

        self.is_fullscreen = False
        self.bind("<F11>", self.toggle_fullscreen)
        self.bind("<Escape>", self.end_fullscreen)
        self.configure(bg="#f4f6f9")

        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("TNotebook.Tab", padding=[15, 5], font=('Helvetica', 11, 'bold'))

        self.notebook = ttk.Notebook(self)
        self.notebook.pack(expand=True, fill="both", padx=10, pady=10)

        self.tab_pelayan = ttk.Frame(self.notebook)
        self.tab_dapur   = ttk.Frame(self.notebook)

        self.notebook.add(self.tab_pelayan, text="Layar Pelayan (Input Pesanan)")
        self.notebook.add(self.tab_dapur,   text="Layar Dapur (Antrean Masak)")

        self.setup_layar_pelayan()
        self.setup_layar_dapur()

        self.antrean_id = []

        if FIREBASE_READY:
            self.refresh_antrean_dapur()
            self.refresh_status_pesanan()
        else:
            messagebox.showerror("Firebase Error", "Kredensial Firebase tidak ditemukan. Aplikasi berjalan tanpa koneksi database.")

    def center_window(self, width, height):
        screen_width  = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        x = int((screen_width / 2) - (width / 2))
        y = int((screen_height / 2) - (height / 2))
        self.geometry(f'{width}x{height}+{x}+{y}')

    def toggle_fullscreen(self, event=None):
        self.is_fullscreen = not self.is_fullscreen
        self.attributes("-fullscreen", self.is_fullscreen)

    def end_fullscreen(self, event=None):
        self.is_fullscreen = False
        self.attributes("-fullscreen", False)

    # ----------------------------------------
    # UI & LOGIKA: LAYAR PELAYAN (ENQUEUE)
    # ----------------------------------------
    def setup_layar_pelayan(self):
        frame = tk.Frame(self.tab_pelayan, bg="white", padx=20, pady=20)
        frame.pack(expand=True, fill="both")

        tk.Label(frame, text="📝 Input Pesanan Baru", font=("Helvetica", 16, "bold"), bg="white").pack(pady=(0, 20))

        tk.Label(frame, text="Nomor Meja:", font=("Helvetica", 12), bg="white").pack(anchor="w")
        self.entry_meja = ttk.Entry(frame, font=("Helvetica", 12))
        self.entry_meja.pack(fill="x", pady=(0, 15))

        tk.Label(frame, text="Daftar Menu (pisahkan dengan koma):", font=("Helvetica", 12), bg="white").pack(anchor="w")
        self.entry_menu = tk.Text(frame, font=("Helvetica", 12), height=5)
        self.entry_menu.pack(fill="x", pady=(0, 20))

        btn_kirim = tk.Button(frame, text="Kirim ke Dapur 🚀", font=("Helvetica", 12, "bold"),
                              bg="#28a745", fg="white", command=self.tambah_pesanan_ke_queue)
        btn_kirim.pack(fill="x", pady=10, ipady=5)

        # ── BARU: Tabel Status Pesanan ──
        tk.Label(frame, text="📋 Status Pesanan", font=("Helvetica", 13, "bold"), bg="white").pack(anchor="w", pady=(20, 5))

        cols = ("meja", "menu", "waktu", "status")
        self.tree_status = ttk.Treeview(frame, columns=cols, show="headings", height=7)
        self.tree_status.heading("meja",   text="Meja")
        self.tree_status.column("meja",    width=60,  anchor="center")
        self.tree_status.heading("menu",   text="Pesanan")
        self.tree_status.column("menu",    width=280, anchor="w")
        self.tree_status.heading("waktu",  text="Waktu")
        self.tree_status.column("waktu",   width=70,  anchor="center")
        self.tree_status.heading("status", text="Status")
        self.tree_status.column("status",  width=100, anchor="center")

        # Warna baris per status
        self.tree_status.tag_configure("menunggu",   background="#fff3cd", foreground="#856404")
        self.tree_status.tag_configure("diproses",   background="#cfe2ff", foreground="#084298")
        self.tree_status.tag_configure("selesai",    background="#d1e7dd", foreground="#0a3622")
        self.tree_status.tag_configure("dibatalkan", background="#f8d7da", foreground="#58151c")

        self.tree_status.pack(fill="x")

    def refresh_status_pesanan(self):
        if not FIREBASE_READY:
            return

        try:
            snapshot = db.reference('antrean_pesanan').get()

            for item in self.tree_status.get_children():
                self.tree_status.delete(item)

            if snapshot:
                # Urutkan terbaru di atas
                semua = sorted(snapshot.items(), key=lambda x: x[1].get("waktu_masuk", ""), reverse=True)
                label_map = {
                    "menunggu":   "⏳ Menunggu",
                    "diproses":   "🔥 Diproses",
                    "selesai":    "✅ Selesai",
                    "dibatalkan": "❌ Dibatalkan",
                }
                for doc_id, data in semua:
                    st        = data.get("status", "menunggu")
                    wkt       = data.get("waktu_masuk", "")
                    waktu_str = wkt[11:16] if len(wkt) > 15 else "-"
                    self.tree_status.insert("", "end", tags=(st,), values=(
                        data.get("meja", "-"),
                        data.get("menu", "-").replace("\n", ", "),
                        waktu_str,
                        label_map.get(st, st),
                    ))
        except Exception as e:
            print(f"Error refresh status: {e}")

        self.after(5000, self.refresh_status_pesanan)

    def tambah_pesanan_ke_queue(self):
        if not FIREBASE_READY:
            messagebox.showwarning("Offline", "Tidak terhubung ke database.")
            return

        meja = self.entry_meja.get().strip()
        menu = self.entry_menu.get("1.0", tk.END).strip()

        if not meja or not menu:
            messagebox.showerror("Error", "Nomor Meja dan Menu tidak boleh kosong!")
            return

        data_pesanan = {
            "meja":        meja,
            "menu":        menu,
            "waktu_masuk": datetime.now().isoformat(),
            "status":      "menunggu"
        }

        try:
            db.reference('antrean_pesanan').push(data_pesanan)
            self.entry_meja.delete(0, tk.END)
            self.entry_menu.delete("1.0", tk.END)
            messagebox.showinfo("Sukses", f"Pesanan Meja {meja} berhasil dikirim ke dapur!")
            self.refresh_antrean_dapur()
            self.refresh_status_pesanan()
        except Exception as e:
            messagebox.showerror("Error", f"Gagal mengirim pesanan: {e}")

    # ----------------------------------------
    # UI & LOGIKA: LAYAR DAPUR (DEQUEUE)
    # ----------------------------------------
    def setup_layar_dapur(self):
        frame = tk.Frame(self.tab_dapur, bg="white", padx=10, pady=10)
        frame.pack(expand=True, fill="both")

        header_frame = tk.Frame(frame, bg="white")
        header_frame.pack(fill="x", pady=(0, 10))

        tk.Label(header_frame, text="👨‍🍳 Antrean Pesanan Dapur", font=("Helvetica", 16, "bold"), bg="white").pack(side="left")

        self.btn_proses = tk.Button(header_frame, text="Selesaikan Pesanan Teratas ✅", font=("Helvetica", 11, "bold"),
                                    bg="#007bff", fg="white", command=self.proses_pesanan_terlama)
        self.btn_proses.pack(side="right", ipady=3, ipadx=10)

        self.btn_batal = tk.Button(header_frame, text="Batalkan Pesanan Terpilih ❌", font=("Helvetica", 11, "bold"),
                                    bg="#dc3545", fg="white", command=self.batalkan_pesanan)
        self.btn_batal.pack(side="right", ipady=3, ipadx=10, padx=(0, 10))

        columns = ("no", "meja", "menu", "waktu")
        self.tree = ttk.Treeview(frame, columns=columns, show="headings", height=15)
        self.tree.heading("no",    text="Antrean")
        self.tree.column("no",     width=60,  anchor="center")
        self.tree.heading("meja",  text="Meja")
        self.tree.column("meja",   width=80,  anchor="center")
        self.tree.heading("menu",  text="Detail Pesanan")
        self.tree.column("menu",   width=350, anchor="w")
        self.tree.heading("waktu", text="Waktu Masuk")
        self.tree.column("waktu",  width=120, anchor="center")

        self.tree.pack(fill="both", expand=True)

    def refresh_antrean_dapur(self):
        if not FIREBASE_READY:
            return

        try:
            snapshot = db.reference('antrean_pesanan').get()

            for item in self.tree.get_children():
                self.tree.delete(item)
            self.antrean_id.clear()

            if snapshot:
                antrean_aktif = [(doc_id, data) for doc_id, data in snapshot.items()
                                 if data.get('status') == 'menunggu']
                antrean_aktif.sort(key=lambda x: x[1].get('waktu_masuk', ''))

                for index, (doc_id, data) in enumerate(antrean_aktif, start=1):
                    self.antrean_id.append(doc_id)
                    wkt       = data.get('waktu_masuk', '')
                    waktu_str = wkt[11:19] if len(wkt) > 18 else "-"
                    self.tree.insert("", "end", values=(
                        f"#{index}",
                        data.get("meja", "-"),
                        data.get("menu", "-").replace("\n", ", "),
                        waktu_str
                    ))

            state = "normal" if self.antrean_id else "disabled"
            self.btn_proses.config(state=state)
            self.btn_batal.config(state=state)

        except Exception as e:
            print(f"Error mengambil data dari RTDB: {e}")

        self.after(5000, self.refresh_antrean_dapur)

    def proses_pesanan_terlama(self):
        if not self.antrean_id:
            messagebox.showinfo("Info", "Tidak ada pesanan dalam antrean.")
            return

        try:
            db.reference(f'antrean_pesanan/{self.antrean_id[0]}').update({
                "status":        "selesai",
                "waktu_selesai": datetime.now().isoformat()
            })
            messagebox.showinfo("Berhasil", "Pesanan teratas berhasil diselesaikan!")
            self.refresh_antrean_dapur()
            self.refresh_status_pesanan()
        except Exception as e:
            messagebox.showerror("Error", f"Gagal memproses pesanan: {e}")

    def batalkan_pesanan(self):
        item_terpilih = self.tree.selection()
        if not item_terpilih:
            messagebox.showinfo("Info", "Silakan klik pesanan di tabel terlebih dahulu untuk dibatalkan.")
            return

        id_dokumen = self.antrean_id[self.tree.index(item_terpilih[0])]
        if messagebox.askyesno("Konfirmasi Batal", "Apakah Anda yakin ingin membatalkan pesanan ini?"):
            try:
                db.reference(f'antrean_pesanan/{id_dokumen}').update({
                    "status":        "dibatalkan",
                    "waktu_selesai": datetime.now().isoformat()
                })
                messagebox.showinfo("Berhasil", "Pesanan telah berhasil dibatalkan.")
                self.refresh_antrean_dapur()
                self.refresh_status_pesanan()
            except Exception as e:
                messagebox.showerror("Error", f"Gagal membatalkan pesanan: {e}")


if __name__ == "__main__":
    app = RestoranKDS()
    app.mainloop()