import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import serial
import serial.tools.list_ports
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.animation as animation
import threading

# --- KONFIGURASI GLOBAL ---
SERIAL_PORT = None
BAUDRATE = 115200

# Variabel penyimpanan data (Merekam dari detik ke-0 tanpa dihapus)
x_data = []
y_setpoint, y_suhu, y_kelembapan, y_pwm = [], [], [], []
sample_count = 0

def get_ports():
    return [port.device for port in serial.tools.list_ports.comports()]

def connect_serial():
    global SERIAL_PORT
    port = port_combobox.get()
    if not port:
        messagebox.showwarning("Peringatan", "Pilih port terlebih dahulu!")
        return
    try:
        SERIAL_PORT = serial.Serial(port, BAUDRATE, timeout=1)
        btn_connect.config(text="Terhubung", state=tk.DISABLED, bg="#27ae60", fg="white")
        threading.Thread(target=read_from_port, daemon=True).start()
    except Exception as e:
        messagebox.showerror("Error Koneksi", f"Gagal terhubung ke {port}:\n{e}")

def send_pid():
    if SERIAL_PORT and SERIAL_PORT.is_open:
        try:
            p = float(entry_p.get())
            i = float(entry_i.get())
            d = float(entry_d.get())
            command = f"{p},{i},{d}\n"
            SERIAL_PORT.write(command.encode('utf-8'))
            print(f"[{sample_count}] Python mengirim: {command.strip()}")
        except ValueError:
            messagebox.showwarning("Input Tidak Valid", "Pastikan nilai Kp, Ki, dan Kd adalah angka! Gunakan TITIK (.)")
    else:
        messagebox.showwarning("Koneksi Terputus", "Silakan hubungkan Serial Port terlebih dahulu.")

def reset_graph():
    global x_data, y_setpoint, y_suhu, y_kelembapan, y_pwm, sample_count
    x_data.clear()
    y_setpoint.clear()
    y_suhu.clear()
    y_kelembapan.clear()
    y_pwm.clear()
    sample_count = 0
    
    var_suhu.set("-- °C")
    var_setpoint.set("-- °C")
    var_kelembapan.set("-- %")
    var_pwm.set("--")

def read_from_port():
    global x_data, y_setpoint, y_suhu, y_kelembapan, y_pwm, sample_count
    while SERIAL_PORT and SERIAL_PORT.is_open:
        try:
            line = SERIAL_PORT.readline().decode('utf-8').strip()
            if line:
                if line.startswith("INFO:"):
                    print(line)
                elif not line.startswith("Setpoint"):
                    data = line.split(',')
                    if len(data) == 4:
                        setpoint, suhu, kelembapan, pwm = map(float, data)
                        x_data.append(sample_count)
                        y_setpoint.append(setpoint)
                        y_suhu.append(suhu)
                        y_kelembapan.append(kelembapan)
                        y_pwm.append(pwm)
                        sample_count += 1
        except Exception:
            pass

def update_plot(frame):
    if not x_data:
        return 

    ax1.clear()
    ax2.clear()
    
    # Tampilan GUI Live (Juga dikunci agar mulai dari 0)
    ax1.plot(x_data, y_suhu, label="Suhu Aktual (°C)", color='#e74c3c', linewidth=2)
    ax1.plot(x_data, y_setpoint, label="Setpoint (°C)", color='#2c3e50', linestyle='--', linewidth=1.5)
    ax1.set_title("Respon Suhu Alat Fermentasi", fontsize=10, fontweight='bold')
    ax1.set_ylabel("Suhu (°C)")
    ax1.set_ylim(0, 100)
    ax1.set_xlim(left=0) # Kunci mulai dari 0
    ax1.legend(loc="lower right")
    ax1.grid(True, linestyle=':', alpha=0.6)
    
    ax2.plot(x_data, y_pwm, label="Output PWM", color='#2980b9', linewidth=1.5)
    ax2.set_title("Sinyal Kendali (SSR)", fontsize=10, fontweight='bold')
    ax2.set_ylabel("PWM (0 - 250)")
    ax2.set_xlabel("Waktu (Sampel)")
    ax2.set_ylim(0, 260)
    ax2.set_xlim(left=0) # Kunci mulai dari 0
    ax2.legend(loc="upper right")
    ax2.grid(True, linestyle=':', alpha=0.6)

    # Update Dashboard LCD
    if len(y_suhu) > 0:
        var_suhu.set(f"{y_suhu[-1]:.1f} °C")
        var_setpoint.set(f"{y_setpoint[-1]:.1f} °C")
        var_kelembapan.set(f"{y_kelembapan[-1]:.1f} %")
        var_pwm.set(f"{int(y_pwm[-1])}")

def save_graph_suhu():
    if not x_data:
        messagebox.showwarning("Peringatan", "Belum ada data untuk disimpan!")
        return
    filepath = filedialog.asksaveasfilename(defaultextension=".png", filetypes=[("PNG files", "*.png")], title="Simpan Grafik Suhu")
    if filepath:
        # Format persis seperti 'grafik6.png'
        fig_temp, ax_temp = plt.subplots(figsize=(8, 5), dpi=150)
        ax_temp.plot(x_data, y_suhu, label="Suhu Aktual (°C)", color='#e74c3c', linewidth=2)
        ax_temp.plot(x_data, y_setpoint, label="Setpoint (°C)", color='#2c3e50', linestyle='--', linewidth=2)
        ax_temp.set_title("Grafik Karakteristik Suhu Terhadap Waktu", fontsize=14, fontweight='bold')
        ax_temp.set_ylabel("Suhu (°C)", fontsize=12)
        ax_temp.set_xlabel("Waktu (Sampel)", fontsize=12)
        
        ax_temp.set_ylim(0, 100)
        ax_temp.set_xlim(left=0, right=max(x_data) if x_data else 10) # Memaksa garis menempel di sumbu Y (titik 0)
        
        ax_temp.legend(loc="upper right")
        ax_temp.grid(True, linestyle='--')
        
        fig_temp.savefig(filepath, bbox_inches='tight')
        plt.close(fig_temp)
        messagebox.showinfo("Sukses", "Grafik Suhu berhasil diunduh secara penuh dari 0!")

def save_graph_pwm():
    if not x_data:
        messagebox.showwarning("Peringatan", "Belum ada data untuk disimpan!")
        return
    filepath = filedialog.asksaveasfilename(defaultextension=".png", filetypes=[("PNG files", "*.png")], title="Simpan Grafik PWM")
    if filepath:
        fig_temp, ax_temp = plt.subplots(figsize=(8, 5), dpi=150)
        ax_temp.plot(x_data, y_pwm, label="Output PWM", color='#2980b9', linewidth=2)
        ax_temp.set_title("Grafik Sinyal Kendali PWM SSR", fontsize=14, fontweight='bold')
        ax_temp.set_ylabel("Nilai PWM (0-250)", fontsize=12)
        ax_temp.set_xlabel("Waktu (Sampel)", fontsize=12)
        
        ax_temp.set_ylim(0, 260)
        ax_temp.set_xlim(left=0, right=max(x_data) if x_data else 10) # Memaksa garis menempel di sumbu Y (titik 0)
        
        ax_temp.legend(loc="upper right")
        ax_temp.grid(True, linestyle='--')
        
        fig_temp.savefig(filepath, bbox_inches='tight')
        plt.close(fig_temp)
        messagebox.showinfo("Sukses", "Grafik PWM berhasil diunduh secara penuh dari 0!")

# --- GUI SETUP KESELURUHAN ---
root = tk.Tk()
root.title("Monitor Fermentasi Bawang Hitam")
root.geometry("1050x700")
root.configure(bg="#ecf0f1")

var_suhu = tk.StringVar(value="-- °C")
var_setpoint = tk.StringVar(value="-- °C")
var_kelembapan = tk.StringVar(value="-- %")
var_pwm = tk.StringVar(value="--")

frame_left = tk.Frame(root, width=300, padx=10, pady=10, bg="#ecf0f1")
frame_left.pack(side=tk.LEFT, fill=tk.Y)

# 1. FRAME KONEKSI ALAT
frame_conn = tk.LabelFrame(frame_left, text="KONEKSI ALAT", font=("Arial", 10, "bold"), bg="#ffffff", padx=10, pady=10)
frame_conn.pack(fill=tk.X, pady=5)
port_combobox = ttk.Combobox(frame_conn, values=get_ports(), state="readonly")
port_combobox.pack(fill=tk.X, pady=(0, 10))
if get_ports(): port_combobox.current(0)
btn_connect = tk.Button(frame_conn, text="Hubungkan", command=connect_serial, bg="#3498db", fg="white", font=("Arial", 10, "bold"), cursor="hand2")
btn_connect.pack(fill=tk.X)

# 2. FRAME DASHBOARD / PEMBACAAN SENSOR
frame_monitor = tk.LabelFrame(frame_left, text="PEMBACAAN SENSOR", font=("Arial", 10, "bold"), bg="#ffffff", padx=10, pady=10)
frame_monitor.pack(fill=tk.X, pady=5)
lbl_font = ("Consolas", 12) 
val_font = ("Consolas", 13, "bold")
tk.Label(frame_monitor, text="SUHU   :", font=lbl_font, bg="#ffffff").grid(row=0, column=0, sticky="w", pady=4)
tk.Label(frame_monitor, textvariable=var_suhu, font=val_font, fg="#c0392b", bg="#ffffff").grid(row=0, column=1, sticky="e", padx=10)
tk.Label(frame_monitor, text="TARGET :", font=lbl_font, bg="#ffffff").grid(row=1, column=0, sticky="w", pady=4)
tk.Label(frame_monitor, textvariable=var_setpoint, font=val_font, fg="#2c3e50", bg="#ffffff").grid(row=1, column=1, sticky="e", padx=10)
tk.Label(frame_monitor, text="LEMBAP :", font=lbl_font, bg="#ffffff").grid(row=2, column=0, sticky="w", pady=4)
tk.Label(frame_monitor, textvariable=var_kelembapan, font=val_font, fg="#16a085", bg="#ffffff").grid(row=2, column=1, sticky="e", padx=10)
tk.Label(frame_monitor, text="PWM SSR:", font=lbl_font, bg="#ffffff").grid(row=3, column=0, sticky="w", pady=4)
tk.Label(frame_monitor, textvariable=var_pwm, font=val_font, fg="#2980b9", bg="#ffffff").grid(row=3, column=1, sticky="e", padx=10)
frame_monitor.grid_columnconfigure(0, weight=1)

# 3. FRAME TUNING PID
frame_pid = tk.LabelFrame(frame_left, text="TUNING PARAMETER", font=("Arial", 10, "bold"), bg="#ffffff", padx=10, pady=10)
frame_pid.pack(fill=tk.X, pady=5)
def create_pid_input(parent, label_text, default_val):
    frm = tk.Frame(parent, bg="#ffffff")
    frm.pack(fill=tk.X, pady=3)
    tk.Label(frm, text=label_text, width=4, anchor="w", bg="#ffffff", font=("Arial", 10, "bold")).pack(side=tk.LEFT)
    ent = tk.Entry(frm, font=("Arial", 11), justify="center")
    ent.insert(0, default_val)
    ent.pack(side=tk.LEFT, fill=tk.X, expand=True)
    return ent

entry_p = create_pid_input(frame_pid, "Kp:", "7.0")
entry_i = create_pid_input(frame_pid, "Ki:", "0.2")
entry_d = create_pid_input(frame_pid, "Kd:", "1.0")
btn_send = tk.Button(frame_pid, text="Kirim Parameter", command=send_pid, bg="#f39c12", fg="white", font=("Arial", 10, "bold"), cursor="hand2")
btn_send.pack(fill=tk.X, pady=(10, 0))

# 4. FRAME KONTROL GRAFIK
frame_ctrl = tk.LabelFrame(frame_left, text="KONTROL GRAFIK", font=("Arial", 10, "bold"), bg="#ffffff", padx=10, pady=10)
frame_ctrl.pack(fill=tk.X, pady=5)
btn_reset = tk.Button(frame_ctrl, text="⚠ RESET GRAFIK ⚠", command=reset_graph, bg="#e74c3c", fg="white", font=("Arial", 10, "bold"), cursor="hand2")
btn_reset.pack(fill=tk.X, pady=2)
btn_save_suhu = tk.Button(frame_ctrl, text="Unduh Grafik Suhu", command=save_graph_suhu, bg="#8e44ad", fg="white", font=("Arial", 10, "bold"), cursor="hand2")
btn_save_suhu.pack(fill=tk.X, pady=(8, 2))
btn_save_pwm = tk.Button(frame_ctrl, text="Unduh Grafik PWM", command=save_graph_pwm, bg="#8e44ad", fg="white", font=("Arial", 10, "bold"), cursor="hand2")
btn_save_pwm.pack(fill=tk.X, pady=2)

# 5. AREA GRAFIK (MATPLOTLIB)
frame_graph = tk.Frame(root, bg="#ecf0f1", relief=tk.GROOVE, borderwidth=2)
frame_graph.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(0, 10), pady=10)
fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(7, 6), dpi=100, facecolor="#ecf0f1")
fig.tight_layout(pad=4.0)
canvas = FigureCanvasTkAgg(fig, master=frame_graph)
canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
ani = animation.FuncAnimation(fig, update_plot, interval=500, cache_frame_data=False)

root.protocol("WM_DELETE_WINDOW", lambda: (root.quit(), root.destroy()))
root.mainloop()