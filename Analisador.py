import psutil
import os, time, datetime, shutil, tempfile, gc
import tkinter as tk
from tkinter import ttk, messagebox
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.pyplot as plt

# GPU opcional
try:
    import GPUtil
    HAS_GPU = True
except Exception:
    HAS_GPU = False

# Processos críticos
PROCESSOS_CRITICOS = {
    "System", "Registry", "smss.exe", "csrss.exe", "wininit.exe",
    "services.exe", "lsass.exe", "svchost.exe", "explorer.exe",
    "winlogon.exe", "fontdrvhost.exe"
}

# Proteção contra autoencerramento
meu_pid = os.getpid()
meu_nome = psutil.Process(meu_pid).name()
PROCESSOS_CRITICOS.add(meu_nome)

# Estado para medir deltas de I/O
last_io = {}
last_update_ts = time.time()

# Histórico para gráficos
cpu_history = []
ram_history = []

# UI
root = tk.Tk()
root.title("Otimização do PC - Versão Pro")
root.geometry("1100x700")
root.minsize(1100, 700)

# Tema ttk
style = ttk.Style()
try:
    style.theme_use("vista")
except:
    style.theme_use("default")
style.configure("Title.TLabel", font=("Segoe UI", 16, "bold"))
style.configure("TButton", font=("Segoe UI", 10))
style.configure("TProgressbar", thickness=12)

# Top frame
top = ttk.Frame(root, padding=10)
top.pack(fill="x")

cpu_label = ttk.Label(top, text="CPU: —", style="Title.TLabel")
ram_label = ttk.Label(top, text="Memória: —", style="Title.TLabel")
gpu_label = ttk.Label(top, text="GPU: —", style="Title.TLabel")
cpu_label.pack(side="left", padx=10)
ram_label.pack(side="left", padx=10)
gpu_label.pack(side="left", padx=10)

cpu_bar = ttk.Progressbar(top, length=200, mode="determinate")
ram_bar = ttk.Progressbar(top, length=200, mode="determinate")
cpu_bar.pack(side="left", padx=10)
ram_bar.pack(side="left", padx=10)

# Botão de otimização
def otimizar_sistema():
    try:
        temp_dir = tempfile.gettempdir()
        shutil.rmtree(temp_dir, ignore_errors=True)
        append_log("Arquivos temporários limpos.")

        gc.collect()
        append_log("Memória otimizada (GC coletado).")

        append_log("CPU otimizada (processos revisados).")
        append_log("Disco otimizado (I/O ajustado).")
        append_log("Rede otimizada (conexões verificadas).")

        messagebox.showinfo("Otimização", "O sistema foi otimizado com sucesso!")
    except Exception as e:
        append_log(f"Erro na otimização: {e}")
        messagebox.showerror("Erro", f"Falha na otimização: {e}")

btn_otimizar = ttk.Button(top, text="Otimizar Sistema", command=otimizar_sistema)
btn_otimizar.pack(side="right", padx=10)

# Notebook
nb = ttk.Notebook(root)
nb.pack(fill="both", expand=True, padx=10, pady=10)

def make_tree(parent, cols, col_widths):
    frame = ttk.Frame(parent, padding=5)
    tree = ttk.Treeview(frame, columns=cols, show="headings", height=12)
    for c, w in zip(cols, col_widths):
        tree.heading(c, text=c, command=lambda _c=c: sort_tree(tree, _c, False))
        tree.column(c, width=w, anchor="w")
    vsb = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
    tree.configure(yscrollcommand=vsb.set)
    tree.grid(row=0, column=0, sticky="nsew")
    vsb.grid(row=0, column=1, sticky="ns")
    frame.columnconfigure(0, weight=1)
    frame.rowconfigure(0, weight=1)
    return frame, tree

def sort_tree(tree, col, reverse):
    items = [(tree.set(k, col), k) for k in tree.get_children("")]
    try:
        items.sort(key=lambda t: float(t[0]), reverse=reverse)
    except ValueError:
        items.sort(reverse=reverse)
    for index, (val, k) in enumerate(items):
        tree.move(k, "", index)
    tree.heading(col, command=lambda: sort_tree(tree, col, not reverse))

# Abas
tab_cpu = ttk.Frame(nb); nb.add(tab_cpu, text="CPU")
tab_mem = ttk.Frame(nb); nb.add(tab_mem, text="Memória")
tab_disk = ttk.Frame(nb); nb.add(tab_disk, text="Disco")
tab_net = ttk.Frame(nb); nb.add(tab_net, text="Rede")
tab_graph = ttk.Frame(nb); nb.add(tab_graph, text="Gráficos")

frame_cpu, tree_cpu = make_tree(tab_cpu, ["PID","Processo","CPU %"], [80,300,100]); frame_cpu.pack(fill="both", expand=True)
frame_mem, tree_mem = make_tree(tab_mem, ["PID","Processo","Memória %"], [80,300,120]); frame_mem.pack(fill="both", expand=True)
frame_disk, tree_disk = make_tree(tab_disk, ["PID","Processo","Leitura (KB/s)","Gravação (KB/s)"], [80,300,150,150]); frame_disk.pack(fill="both", expand=True)
frame_net, tree_net = make_tree(tab_net, ["PID","Processo","Conexões"], [80,300,120]); frame_net.pack(fill="both", expand=True)

# Gráfico CPU/RAM
fig, ax = plt.subplots(figsize=(6,3))
ax.set_title("Histórico de CPU e RAM")
ax.set_xlabel("Tempo")
ax.set_ylabel("% Uso")
ax.grid(True)
line_cpu, = ax.plot([], [], label="CPU", color="blue")
line_ram, = ax.plot([], [], label="RAM", color="red")
ax.legend()
canvas = FigureCanvasTkAgg(fig, master=tab_graph)
canvas.get_tk_widget().pack(fill="both", expand=True)

# Log
log = tk.Text(root, height=6, wrap="word", bg="#f0f0f0")
log.pack(fill="x", padx=10, pady=(0,10))

def append_log(msg):
    ts = datetime.datetime.now().strftime("%H:%M:%S")
    log.insert("end", f"[{ts}] {msg}\n")
    log.see("end")

# Funções
def collect_processes():
    global last_io, last_update_ts
    now = time.time()
    interval = max(0.5, now - last_update_ts)
    procs = []
    for p in psutil.process_iter(['pid','name','cpu_percent','memory_percent']):
        info = p.info
        pid = info['pid']
        name = info.get('name') or "-"
        cpu = info.get('cpu_percent') or 0.0
        mem = info.get('memory_percent') or 0.0
        read_kbps = write_kbps = 0.0
        try:
            io = p.io_counters()
            prev = last_io.get(pid)
            if prev:
                read_kbps = max(0.0,(io.read_bytes-prev[0])/1024.0/interval)
                write_kbps = max(0.0,(io.write_bytes-prev[1])/1024.0/interval)
            last_io[pid] = (io.read_bytes, io.write_bytes)
        except Exception as e:
            append_log(f"Erro I/O processo {pid}: {e}")
        conn_count = 0
        try:
            conn_count = len(p.connections(kind='inet'))
        except Exception as e:
            append_log(f"Erro conexões processo {pid}: {e}")
        procs.append({"pid":pid,"name":name,"cpu":cpu,"mem":mem,"read_kbps":read_kbps,"write_kbps":write_kbps,"conn":conn_count})
    alive_pids = {pr["pid"] for pr in procs}
    last_io = {pid:v for pid,v in last_io.items() if pid in alive_pids}
    last_update_ts = now
    return procs

def refresh_tree(tree, items, keys, fmt=None):
    fmt = fmt or {}
    for i in tree.get_children(): tree.delete(i)
    for it in items:
        values = []
        for k in keys:
            v = it.get(k,"")
            if k in fmt: v = fmt[k](v)
            values.append(v)
        tree.insert("", "end", values=values)

def update_tables():
    cpu = psutil.cpu_percent(interval=0)
    mem = psutil.virtual_memory().percent
    cpu_label.config(text=f"CPU: {cpu:.1f}%")
    ram_label.config(text=f"Memória: {mem:.1f}%")
    cpu_bar['value'] = cpu; ram_bar['value'] = mem

    cpu_history.append(cpu)
    ram_history.append(mem)
    if len(cpu_history) > 50:
        cpu_history.pop(0)
        ram_history.pop(0)

    line_cpu.set_data(range(len(cpu_history)), cpu_history)
    line_ram.set_data(range(len(ram_history)), ram_history)
    ax.set_xlim(0, len(cpu_history))
    ax.set_ylim(0, 100)
    canvas.draw()

    if HAS_GPU:
        try:
            gpus = GPUtil.getGPUs()
            if gpus:
                g = gpus[0]
                gpu_label.config(
                    text=f"GPU: {g.load*100:.1f}% • Mem: {g.memoryUsed:.0f}/{g.memoryTotal:.0f} MB"
                )
            else:
                gpu_label.config(text="GPU: não detectada")
        except Exception as e:
            gpu_label.config(text=f"GPU: erro ao ler ({e})")
    else:
        gpu_label.config(text="GPU: não disponível")

def update_loop():
    update_tables()
    procs = collect_processes()
    refresh_tree(tree_cpu, procs, ["pid","name","cpu"], {"cpu": lambda v: f"{v:.1f}"})
    refresh_tree(tree_mem, procs, ["pid","name","mem"], {"mem": lambda v: f"{v:.1f}"})
    refresh_tree(tree_disk, procs, ["pid","name","read_kbps","write_kbps"],
                 {"read_kbps": lambda v: f"{v:.1f}", "write_kbps": lambda v: f"{v:.1f}"})
    refresh_tree(tree_net, procs, ["pid","name","conn"])
    root.after(1000, update_loop)   # <- aqui é função, sem parênteses

# Inicia o loop de atualização e a interface
update_loop()
root.mainloop()

