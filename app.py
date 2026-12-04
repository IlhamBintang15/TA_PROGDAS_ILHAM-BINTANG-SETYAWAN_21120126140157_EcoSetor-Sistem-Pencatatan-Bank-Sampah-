"""
app.py - Tampilan (GUI) Bank Sampah dengan Tkinter.

Jalankan:  python app.py
Semua logika ada di logika.py. File ini hanya mengurus tampilan.
"""

import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime

from logika import BankSampah, FILE_DATA, MIN_PENARIKAN, periksa_rentang_tanggal


def rupiah(angka):
    return "Rp" + "{:,}".format(int(angka)).replace(",", ".")


def kg(angka):
    return f"{angka:.2f} kg"


class AplikasiBankSampah(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("EcoSetor - Bank Sampah")
        self.geometry("900x580")
        self.minsize(820, 520)

        self.bank = BankSampah.muat(FILE_DATA)

        # Filter tanggal Riwayat yang sedang diterapkan (None = tanpa batas)
        self.filter_awal = None
        self.filter_akhir = None

        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True, padx=8, pady=8)

        self._buat_tab_nasabah()
        self._buat_tab_setoran()
        self._buat_tab_penarikan()
        self._buat_tab_riwayat()
        self._buat_tab_rekap()

        self.refresh_semua()

    # ------------------------------------------------------------------
    # Pembantu
    # ------------------------------------------------------------------
    def _tabel(self, parent, kolom):
        """kolom = list of (judul, lebar). Mengembalikan Treeview."""
        wadah = ttk.Frame(parent)
        wadah.pack(fill="both", expand=True, pady=(10, 0))
        nama_kolom = [judul for judul, _ in kolom]
        tree = ttk.Treeview(wadah, columns=nama_kolom, show="headings", height=12)
        for judul, lebar in kolom:
            tree.heading(judul, text=judul)
            tree.column(judul, width=lebar, anchor="w")
        scroll = ttk.Scrollbar(wadah, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=scroll.set)
        tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        return tree

    @staticmethod
    def _kosongkan(tree):
        for item in tree.get_children():
            tree.delete(item)

    @staticmethod
    def _label_nasabah(n):
        return f"{n.id} - {n.nama}"

    @staticmethod
    def _ambil_id(teks):
        return teks.split(" - ")[0].strip()

    def _simpan_dan_refresh(self):
        self.bank.simpan(FILE_DATA)
        self.refresh_semua()

    # ------------------------------------------------------------------
    # Tab 1: Nasabah
    # ------------------------------------------------------------------
    def _buat_tab_nasabah(self):
        tab = ttk.Frame(self.notebook, padding=12)
        self.notebook.add(tab, text="Nasabah")

        form = ttk.Frame(tab)
        form.pack(fill="x")
        self.var_nama = tk.StringVar()
        self.var_alamat = tk.StringVar()
        ttk.Label(form, text="Nama").grid(row=0, column=0, sticky="w")
        ttk.Entry(form, textvariable=self.var_nama, width=28).grid(row=0, column=1, padx=6)
        ttk.Label(form, text="Alamat / RT").grid(row=0, column=2, sticky="w")
        ttk.Entry(form, textvariable=self.var_alamat, width=28).grid(row=0, column=3, padx=6)
        ttk.Button(form, text="Daftarkan", command=self.aksi_daftar).grid(row=0, column=4, padx=6)

        self.tree_nasabah = self._tabel(tab, [
            ("ID", 70), ("Nama", 200), ("Alamat / RT", 200),
            ("Saldo", 110), ("Total berat", 110), ("Level", 100),
        ])

    def aksi_daftar(self):
        try:
            n = self.bank.tambah_nasabah(self.var_nama.get(), self.var_alamat.get())
        except ValueError as e:
            messagebox.showerror("Gagal", str(e))
            return
        self.var_nama.set("")
        self.var_alamat.set("")
        self._simpan_dan_refresh()
        messagebox.showinfo("Berhasil", f"Nasabah terdaftar dengan ID {n.id}.")

    # ------------------------------------------------------------------
    # Tab 2: Setoran
    # ------------------------------------------------------------------
    def _buat_tab_setoran(self):
        tab = ttk.Frame(self.notebook, padding=12)
        self.notebook.add(tab, text="Setoran")

        self.var_setor_nasabah = tk.StringVar()
        self.var_setor_kategori = tk.StringVar()
        self.var_setor_berat = tk.StringVar()

        form = ttk.Frame(tab)
        form.pack(anchor="w")
        ttk.Label(form, text="Nasabah").grid(row=0, column=0, sticky="w", pady=4)
        self.cb_setor_nasabah = ttk.Combobox(form, textvariable=self.var_setor_nasabah,
                                             state="readonly", width=34)
        self.cb_setor_nasabah.grid(row=0, column=1, padx=8)
        ttk.Label(form, text="Kategori").grid(row=1, column=0, sticky="w", pady=4)
        self.cb_setor_kategori = ttk.Combobox(form, textvariable=self.var_setor_kategori,
                                              state="readonly", width=34)
        self.cb_setor_kategori.grid(row=1, column=1, padx=8)
        ttk.Label(form, text="Berat (kg)").grid(row=2, column=0, sticky="w", pady=4)
        ttk.Entry(form, textvariable=self.var_setor_berat, width=36).grid(row=2, column=1, padx=8)
        ttk.Button(form, text="Catat setoran", command=self.aksi_setor).grid(
            row=3, column=1, sticky="w", padx=8, pady=10)

        self.lbl_setor_info = ttk.Label(tab, text="", justify="left")
        self.lbl_setor_info.pack(anchor="w", pady=6)

    def aksi_setor(self):
        if self.var_setor_nasabah.get() == "":
            messagebox.showerror("Gagal", "Pilih nasabah dulu.")
            return
        if self.var_setor_kategori.get() == "":
            messagebox.showerror("Gagal", "Pilih kategori sampah dulu.")
            return
        try:
            berat = float(self.var_setor_berat.get().replace(",", "."))
        except ValueError:
            messagebox.showerror("Gagal", "Berat harus berupa angka.")
            return

        id_nasabah = self._ambil_id(self.var_setor_nasabah.get())
        try:
            t = self.bank.catat_setoran(id_nasabah, self.var_setor_kategori.get(), berat)
        except ValueError as e:
            messagebox.showerror("Gagal", str(e))
            return

        n = self.bank.cari_nasabah(id_nasabah)
        self.lbl_setor_info.config(text=(
            f"Setoran tercatat: {t.kategori}, {kg(t.berat)}\n"
            f"Bonus level: {t.bonus_persen}%\n"
            f"Nilai: {rupiah(t.nominal)}\n"
            f"Saldo {n.nama}: {rupiah(n.saldo)} (level {n.level()})"
        ))
        self.var_setor_berat.set("")
        self._simpan_dan_refresh()

    # ------------------------------------------------------------------
    # Tab 3: Penarikan
    # ------------------------------------------------------------------
    def _buat_tab_penarikan(self):
        tab = ttk.Frame(self.notebook, padding=12)
        self.notebook.add(tab, text="Penarikan")

        self.var_tarik_nasabah = tk.StringVar()
        self.var_tarik_jumlah = tk.StringVar()

        form = ttk.Frame(tab)
        form.pack(anchor="w")
        ttk.Label(form, text="Nasabah").grid(row=0, column=0, sticky="w", pady=4)
        self.cb_tarik_nasabah = ttk.Combobox(form, textvariable=self.var_tarik_nasabah,
                                             state="readonly", width=34)
        self.cb_tarik_nasabah.grid(row=0, column=1, padx=8)
        self.cb_tarik_nasabah.bind("<<ComboboxSelected>>", lambda e: self._update_saldo_tarik())
        ttk.Label(form, text="Jumlah (Rp)").grid(row=1, column=0, sticky="w", pady=4)
        ttk.Entry(form, textvariable=self.var_tarik_jumlah, width=36).grid(row=1, column=1, padx=8)
        ttk.Button(form, text="Tarik saldo", command=self.aksi_tarik).grid(
            row=2, column=1, sticky="w", padx=8, pady=10)

        self.lbl_tarik_info = ttk.Label(tab, text="", justify="left")
        self.lbl_tarik_info.pack(anchor="w", pady=6)

    def _update_saldo_tarik(self):
        teks = self.var_tarik_nasabah.get()
        if teks == "":
            self.lbl_tarik_info.config(text="")
            return
        n = self.bank.cari_nasabah(self._ambil_id(teks))
        self.lbl_tarik_info.config(text=(
            f"Saldo saat ini: {rupiah(n.saldo)}\n"
            f"Minimal penarikan: {rupiah(MIN_PENARIKAN)}"
        ))

    def aksi_tarik(self):
        if self.var_tarik_nasabah.get() == "":
            messagebox.showerror("Gagal", "Pilih nasabah dulu.")
            return
        try:
            jumlah = int(self.var_tarik_jumlah.get().replace(".", "").replace(",", ""))
        except ValueError:
            messagebox.showerror("Gagal", "Jumlah harus berupa angka.")
            return
        try:
            self.bank.tarik_saldo(self._ambil_id(self.var_tarik_nasabah.get()), jumlah)
        except ValueError as e:
            messagebox.showerror("Gagal", str(e))
            return
        self.var_tarik_jumlah.set("")
        self._simpan_dan_refresh()
        self._update_saldo_tarik()
        messagebox.showinfo("Berhasil", f"Penarikan {rupiah(jumlah)} tercatat.")

    # ------------------------------------------------------------------
    # Tab 4: Riwayat
    # ------------------------------------------------------------------
    def _buat_tab_riwayat(self):
        tab = ttk.Frame(self.notebook, padding=12)
        self.notebook.add(tab, text="Riwayat")

        atas = ttk.Frame(tab)
        atas.pack(fill="x")

        # Satu baris: Nasabah | Dari tanggal | Sampai tanggal | Reset
        self.var_riwayat_filter = tk.StringVar(value="Semua")
        self.var_tgl_awal = tk.StringVar(value="Semua")
        self.var_tgl_akhir = tk.StringVar(value="Semua")

        ttk.Label(atas, text="Nasabah").grid(row=0, column=0, sticky="w")
        self.cb_riwayat = ttk.Combobox(atas, textvariable=self.var_riwayat_filter,
                                       state="readonly", width=24)
        self.cb_riwayat.grid(row=0, column=1, padx=(6, 14))
        self.cb_riwayat.bind("<<ComboboxSelected>>", lambda e: self._isi_riwayat())

        ttk.Label(atas, text="Dari tanggal").grid(row=0, column=2, sticky="w")
        self.cb_tgl_awal = ttk.Combobox(atas, textvariable=self.var_tgl_awal,
                                        state="readonly", width=11)
        self.cb_tgl_awal.grid(row=0, column=3, padx=(6, 14))
        self.cb_tgl_awal.bind("<<ComboboxSelected>>", lambda e: self.aksi_filter_riwayat())

        ttk.Label(atas, text="Sampai tanggal").grid(row=0, column=4, sticky="w")
        self.cb_tgl_akhir = ttk.Combobox(atas, textvariable=self.var_tgl_akhir,
                                         state="readonly", width=11)
        self.cb_tgl_akhir.grid(row=0, column=5, padx=(6, 14))
        self.cb_tgl_akhir.bind("<<ComboboxSelected>>", lambda e: self.aksi_filter_riwayat())

        ttk.Button(atas, text="Reset filter", command=self.reset_filter_riwayat).grid(row=0, column=6)

        self.lbl_riwayat_info = ttk.Label(tab, text="")
        self.lbl_riwayat_info.pack(anchor="w", pady=(8, 0))

        self.tree_riwayat = self._tabel(tab, [
            ("Tanggal", 130), ("Nasabah", 150), ("Jenis", 70),
            ("Kategori", 90), ("Berat", 90), ("Bonus", 60), ("Nominal", 120),
        ])

    def aksi_filter_riwayat(self):
        # "Semua" berarti tanpa batas, diubah jadi teks kosong untuk diperiksa
        awal_teks = "" if self.var_tgl_awal.get() == "Semua" else self.var_tgl_awal.get()
        akhir_teks = "" if self.var_tgl_akhir.get() == "Semua" else self.var_tgl_akhir.get()
        try:
            awal, akhir = periksa_rentang_tanggal(awal_teks, akhir_teks)
        except ValueError as e:
            messagebox.showerror("Gagal", str(e))
            # kembalikan pilihan ke filter yang terakhir berlaku
            self.var_tgl_awal.set(self.filter_awal or "Semua")
            self.var_tgl_akhir.set(self.filter_akhir or "Semua")
            return
        self.filter_awal = awal
        self.filter_akhir = akhir
        self._isi_riwayat()

    def reset_filter_riwayat(self):
        self.var_riwayat_filter.set("Semua")
        self.var_tgl_awal.set("Semua")
        self.var_tgl_akhir.set("Semua")
        self.filter_awal = None
        self.filter_akhir = None
        self._isi_riwayat()

    def _isi_riwayat(self):
        self._kosongkan(self.tree_riwayat)
        pilihan = self.var_riwayat_filter.get()
        id_filter = None if pilihan in ("", "Semua") else self._ambil_id(pilihan)
        hasil = self.bank.riwayat(id_filter, self.filter_awal, self.filter_akhir)
        for t in hasil:
            nama = self.bank.cari_nasabah(t.id_nasabah).nama
            self.tree_riwayat.insert("", "end", values=(
                t.tanggal, nama, t.jenis, t.kategori,
                kg(t.berat) if t.jenis == "setor" else "-",
                f"{t.bonus_persen}%" if t.jenis == "setor" else "-",
                rupiah(t.nominal),
            ))
        self.lbl_riwayat_info.config(text=f"Menampilkan {len(hasil)} transaksi")

    # ------------------------------------------------------------------
    # Tab 5: Rekap bulanan
    # ------------------------------------------------------------------
    def _buat_tab_rekap(self):
        tab = ttk.Frame(self.notebook, padding=12)
        self.notebook.add(tab, text="Rekap")

        atas = ttk.Frame(tab)
        atas.pack(fill="x")
        sekarang = datetime.now()
        self.var_rekap_bulan = tk.StringVar(value=str(sekarang.month))
        self.var_rekap_tahun = tk.StringVar(value=str(sekarang.year))
        ttk.Label(atas, text="Bulan").pack(side="left")
        ttk.Spinbox(atas, from_=1, to=12, width=4, textvariable=self.var_rekap_bulan).pack(side="left", padx=6)
        ttk.Label(atas, text="Tahun").pack(side="left")
        ttk.Spinbox(atas, from_=2020, to=2100, width=6, textvariable=self.var_rekap_tahun).pack(side="left", padx=6)
        ttk.Button(atas, text="Tampilkan", command=self.aksi_rekap).pack(side="left", padx=6)

        self.tree_rekap = self._tabel(tab, [("Kategori", 160), ("Total berat", 140), ("Total nilai", 140)])
        self.lbl_rekap = ttk.Label(tab, text="", justify="left")
        self.lbl_rekap.pack(anchor="w", pady=8)

    def aksi_rekap(self):
        try:
            bulan = int(self.var_rekap_bulan.get())
            tahun = int(self.var_rekap_tahun.get())
            if not 1 <= bulan <= 12:
                raise ValueError
        except ValueError:
            messagebox.showerror("Gagal", "Bulan harus 1 sampai 12 dan tahun harus berupa angka.")
            return

        hasil = self.bank.rekap_bulanan(tahun, bulan)
        self._kosongkan(self.tree_rekap)
        for nama, isi in hasil["per_kategori"].items():
            self.tree_rekap.insert("", "end", values=(nama, kg(isi["kg"]), rupiah(isi["rupiah"])))

        teks = f"Total: {kg(hasil['total_kg'])}, {rupiah(hasil['total_rupiah'])}\n"
        if hasil["top_nasabah"] is None:
            teks += "Belum ada setoran pada bulan ini."
        else:
            nama, berat = hasil["top_nasabah"]
            teks += f"Nasabah teratas: {nama} ({kg(berat)})"
        self.lbl_rekap.config(text=teks)

    # ------------------------------------------------------------------
    # Penyegaran seluruh tampilan
    # ------------------------------------------------------------------
    def refresh_semua(self):
        daftar_nasabah = [self._label_nasabah(n) for n in self.bank.nasabah]
        daftar_kategori = [k.nama for k in self.bank.kategori]

        self.cb_setor_nasabah["values"] = daftar_nasabah
        self.cb_tarik_nasabah["values"] = daftar_nasabah
        self.cb_riwayat["values"] = ["Semua"] + daftar_nasabah
        self.cb_setor_kategori["values"] = daftar_kategori
        daftar_tanggal = ["Semua"] + self.bank.tanggal_tersedia()
        self.cb_tgl_awal["values"] = daftar_tanggal
        self.cb_tgl_akhir["values"] = daftar_tanggal

        self._kosongkan(self.tree_nasabah)
        for n in self.bank.nasabah:
            self.tree_nasabah.insert("", "end", values=(
                n.id, n.nama, n.alamat, rupiah(n.saldo), kg(n.total_berat), n.level(),
            ))
        self._isi_riwayat()


if __name__ == "__main__":
    AplikasiBankSampah().mainloop()
