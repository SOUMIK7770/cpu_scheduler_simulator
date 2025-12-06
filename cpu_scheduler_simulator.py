# python cpu_scheduler_simulator.py
# made by Soumik 
# An Intelligent CPU Scheduler Simulator with GUI using Tkinter and Matplotlib
# install required libraries: tkinter, matplotlib
# pip install matplotlib


import tkinter as tk
from tkinter import ttk, messagebox
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg


class Process:
    def __init__(self, pid, arrival, burst, priority):
        self.pid = pid
        self.arrival = arrival
        self.burst = burst
        self.priority = priority


# ============ SCHEDULING CORE ============

def simulate_fcfs(processes):
    # Non-preemptive FCFS
    processes = sorted(processes, key=lambda p: p.arrival)
    time = 0
    gantt = []

    for p in processes:
        if time < p.arrival:
            # CPU idle
            gantt.append({"pid": "IDLE", "start": time, "end": p.arrival})
            time = p.arrival
        start = time
        end = time + p.burst
        gantt.append({"pid": p.pid, "start": start, "end": end})
        time = end

    return gantt


def simulate_sjf_np(processes):
    # Non-preemptive SJF
    remaining = processes[:]
    time = 0
    gantt = []
    completed = []

    remaining.sort(key=lambda p: p.arrival)

    while remaining:
        # collect ready processes
        ready = [p for p in remaining if p.arrival <= time]
        if not ready:
            # jump to next arrival
            next_arrival = remaining[0].arrival
            if time < next_arrival:
                gantt.append({"pid": "IDLE", "start": time, "end": next_arrival})
                time = next_arrival
            continue

        # choose process with smallest burst
        p = min(ready, key=lambda x: x.burst)
        remaining.remove(p)

        start = time
        end = time + p.burst
        gantt.append({"pid": p.pid, "start": start, "end": end})
        time = end
        completed.append(p)

    return gantt


def simulate_priority_np(processes):
    # Non-preemptive Priority Scheduling (lower priority value = higher priority)
    remaining = processes[:]
    time = 0
    gantt = []

    remaining.sort(key=lambda p: p.arrival)

    while remaining:
        ready = [p for p in remaining if p.arrival <= time]
        if not ready:
            next_arrival = remaining[0].arrival
            if time < next_arrival:
                gantt.append({"pid": "IDLE", "start": time, "end": next_arrival})
                time = next_arrival
            continue

        # choose highest priority (smallest priority value)
        p = min(ready, key=lambda x: (x.priority, x.arrival))
        remaining.remove(p)

        start = time
        end = time + p.burst
        gantt.append({"pid": p.pid, "start": start, "end": end})
        time = end

    return gantt


def simulate_rr(processes, quantum):
    # Round Robin (preemptive)
    if quantum <= 0:
        raise ValueError("Quantum must be positive")

    # sort by arrival time
    processes = sorted(processes, key=lambda p: p.arrival)
    time = 0
    gantt = []
    remaining_time = {p.pid: p.burst for p in processes}
    first_start = {p.pid: None for p in processes}

    ready_queue = []
    idx = 0  # pointer over sorted processes list

    # helper to move newly arrived processes to ready_queue
    def enqueue_new_arrivals(current_time):
        nonlocal idx
        while idx < len(processes) and processes[idx].arrival <= current_time:
            ready_queue.append(processes[idx])
            idx += 1

    enqueue_new_arrivals(time)

    while ready_queue or idx < len(processes):
        if not ready_queue:
            # CPU idle until next arrival
            next_arrival = processes[idx].arrival
            if time < next_arrival:
                gantt.append({"pid": "IDLE", "start": time, "end": next_arrival})
                time = next_arrival
            enqueue_new_arrivals(time)
            continue

        p = ready_queue.pop(0)

        if first_start[p.pid] is None:
            first_start[p.pid] = time

        run_time = min(quantum, remaining_time[p.pid])
        start = time
        end = time + run_time
        gantt.append({"pid": p.pid, "start": start, "end": end})
        time = end
        remaining_time[p.pid] -= run_time

        # enqueue processes that arrived during this time slice
        enqueue_new_arrivals(time)

        if remaining_time[p.pid] > 0:
            ready_queue.append(p)

    return gantt


def compute_metrics(processes, gantt):
    # processes: list of Process
    # gantt: list of {pid, start, end}
    pids = [p.pid for p in processes]
    arrival = {p.pid: p.arrival for p in processes}
    burst = {p.pid: p.burst for p in processes}

    completion = {pid: 0 for pid in pids}
    first_start = {pid: None for pid in pids}

    for block in gantt:
        pid = block["pid"]
        if pid == "IDLE":
            continue
        start = block["start"]
        end = block["end"]
        completion[pid] = max(completion[pid], end)
        if first_start[pid] is None or start < first_start[pid]:
            first_start[pid] = start

    metrics = {}
    total_wt = 0
    total_tat = 0
    n = len(processes)

    for pid in pids:
        ct = completion[pid]
        tat = ct - arrival[pid]
        wt = tat - burst[pid]
        rt = first_start[pid] - arrival[pid] if first_start[pid] is not None else 0
        metrics[pid] = {
            "CT": ct,
            "TAT": tat,
            "WT": wt,
            "RT": rt,
        }
        total_wt += wt
        total_tat += tat

    total_time = 0
    if gantt:
        total_time = gantt[-1]["end"]

    avg_wt = total_wt / n if n > 0 else 0
    avg_tat = total_tat / n if n > 0 else 0
    throughput = n / total_time if total_time > 0 else 0

    summary = {
        "avg_wt": avg_wt,
        "avg_tat": avg_tat,
        "throughput": throughput,
        "total_time": total_time,
    }

    return metrics, summary


def run_scheduler(processes, algo_name, quantum=None):
    if not processes:
        return [], {}, {}

    if algo_name == "FCFS":
        gantt = simulate_fcfs(processes)
    elif algo_name == "SJF":
        gantt = simulate_sjf_np(processes)
    elif algo_name == "Priority":
        gantt = simulate_priority_np(processes)
    elif algo_name == "Round Robin":
        if quantum is None:
            raise ValueError("Quantum required for Round Robin")
        gantt = simulate_rr(processes, quantum)
    else:
        raise ValueError("Unknown algorithm")

    metrics, summary = compute_metrics(processes, gantt)
    return gantt, metrics, summary


# ============ GUI ============

class CPUSchedulerGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Intelligent CPU Scheduler Simulator")
        self.root.geometry("1100x650")

        self.processes = []

        self.create_widgets()

    def create_widgets(self):
        # ----- Left frame: Input -----
        left_frame = ttk.Frame(self.root, padding=10)
        left_frame.pack(side=tk.LEFT, fill=tk.Y)

        ttk.Label(left_frame, text="Process Input", font=("Arial", 12, "bold")).pack(anchor=tk.W, pady=(0, 10))

        form_frame = ttk.Frame(left_frame)
        form_frame.pack(anchor=tk.W)

        ttk.Label(form_frame, text="PID:").grid(row=0, column=0, sticky=tk.W, pady=2)
        self.pid_entry = ttk.Entry(form_frame, width=10)
        self.pid_entry.grid(row=0, column=1, pady=2)

        ttk.Label(form_frame, text="Arrival Time:").grid(row=1, column=0, sticky=tk.W, pady=2)
        self.arrival_entry = ttk.Entry(form_frame, width=10)
        self.arrival_entry.grid(row=1, column=1, pady=2)

        ttk.Label(form_frame, text="Burst Time:").grid(row=2, column=0, sticky=tk.W, pady=2)
        self.burst_entry = ttk.Entry(form_frame, width=10)
        self.burst_entry.grid(row=2, column=1, pady=2)

        ttk.Label(form_frame, text="Priority (lower = higher):").grid(row=3, column=0, sticky=tk.W, pady=2)
        self.priority_entry = ttk.Entry(form_frame, width=10)
        self.priority_entry.grid(row=3, column=1, pady=2)

        add_btn = ttk.Button(left_frame, text="Add Process", command=self.add_process)
        add_btn.pack(anchor=tk.W, pady=(10, 5))

        clear_btn = ttk.Button(left_frame, text="Clear All", command=self.clear_processes)
        clear_btn.pack(anchor=tk.W, pady=(0, 10))

        # Algorithm selection
        algo_frame = ttk.LabelFrame(left_frame, text="Scheduling Settings", padding=10)
        algo_frame.pack(anchor=tk.W, fill=tk.X)

        ttk.Label(algo_frame, text="Algorithm:").grid(row=0, column=0, sticky=tk.W, pady=2)
        self.algo_var = tk.StringVar()
        self.algo_combo = ttk.Combobox(
            algo_frame,
            textvariable=self.algo_var,
            values=["FCFS", "SJF", "Priority", "Round Robin"],
            state="readonly",
            width=15
        )
        self.algo_combo.grid(row=0, column=1, pady=2)
        self.algo_combo.current(0)
        self.algo_combo.bind("<<ComboboxSelected>>", self.on_algo_change)

        ttk.Label(algo_frame, text="Time Quantum:").grid(row=1, column=0, sticky=tk.W, pady=2)
        self.quantum_entry = ttk.Entry(algo_frame, width=10, state="disabled")
        self.quantum_entry.grid(row=1, column=1, pady=2)

        run_btn = ttk.Button(algo_frame, text="Run Simulation", command=self.run_simulation)
        run_btn.grid(row=2, column=0, columnspan=2, pady=(10, 5))

        reset_btn = ttk.Button(algo_frame, text="Reset Output", command=self.reset_output)
        reset_btn.grid(row=3, column=0, columnspan=2, pady=(0, 5))

        # ----- Center frame: Process table -----
        center_frame = ttk.Frame(self.root, padding=10)
        center_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        ttk.Label(center_frame, text="Process List", font=("Arial", 12, "bold")).pack(anchor=tk.W)

        columns = ("PID", "Arrival", "Burst", "Priority")
        self.proc_table = ttk.Treeview(center_frame, columns=columns, show="headings", height=8)
        for col in columns:
            self.proc_table.heading(col, text=col)
            self.proc_table.column(col, width=80, anchor=tk.CENTER)
        self.proc_table.pack(fill=tk.X, pady=(5, 10))

        # ----- Metrics table -----
        metrics_label = ttk.Label(center_frame, text="Process Metrics", font=("Arial", 12, "bold"))
        metrics_label.pack(anchor=tk.W, pady=(10, 0))

        m_columns = ("PID", "CT", "TAT", "WT", "RT")
        self.metrics_table = ttk.Treeview(center_frame, columns=m_columns, show="headings", height=8)
        for col in m_columns:
            self.metrics_table.heading(col, text=col)
            self.metrics_table.column(col, width=80, anchor=tk.CENTER)
        self.metrics_table.pack(fill=tk.X, pady=(5, 5))

        self.summary_label = ttk.Label(center_frame, text="Summary: ", font=("Arial", 10))
        self.summary_label.pack(anchor=tk.W, pady=(5, 0))

        # ----- Right frame: Gantt chart -----
        right_frame = ttk.Frame(self.root, padding=10)
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

        ttk.Label(right_frame, text="Gantt Chart", font=("Arial", 12, "bold")).pack(anchor=tk.W)

        self.fig = Figure(figsize=(5, 3), dpi=100)
        self.ax = self.fig.add_subplot(111)
        self.ax.set_xlabel("Time")
        self.ax.set_ylabel("Process")

        self.canvas = FigureCanvasTkAgg(self.fig, master=right_frame)
        self.canvas_widget = self.canvas.get_tk_widget()
        self.canvas_widget.pack(fill=tk.BOTH, expand=True)

    def on_algo_change(self, event=None):
        algo = self.algo_var.get()
        if algo == "Round Robin":
            self.quantum_entry.configure(state="normal")
        else:
            self.quantum_entry.configure(state="disabled")
            self.quantum_entry.delete(0, tk.END)

    def add_process(self):
        pid = self.pid_entry.get().strip()
        arrival = self.arrival_entry.get().strip()
        burst = self.burst_entry.get().strip()
        priority = self.priority_entry.get().strip()

        if not pid or not arrival or not burst:
            messagebox.showerror("Error", "PID, Arrival Time, and Burst Time are required.")
            return

        try:
            arrival = int(arrival)
            burst = int(burst)
            if not priority:
                priority = 0
            else:
                priority = int(priority)
            if arrival < 0 or burst <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Error", "Arrival/Burst/Priority must be valid integers (burst > 0, arrival >= 0).")
            return

        p = Process(pid, arrival, burst, priority)
        self.processes.append(p)
        self.proc_table.insert("", tk.END, values=(pid, arrival, burst, priority))

        # clear input fields
        self.pid_entry.delete(0, tk.END)
        self.arrival_entry.delete(0, tk.END)
        self.burst_entry.delete(0, tk.END)
        self.priority_entry.delete(0, tk.END)

    def clear_processes(self):
        self.processes = []
        for item in self.proc_table.get_children():
            self.proc_table.delete(item)

    def reset_output(self):
        for item in self.metrics_table.get_children():
            self.metrics_table.delete(item)
        self.summary_label.config(text="Summary: ")
        self.ax.clear()
        self.ax.set_xlabel("Time")
        self.ax.set_ylabel("Process")
        self.canvas.draw()

    def run_simulation(self):
        if not self.processes:
            messagebox.showwarning("Warning", "No processes added.")
            return

        algo = self.algo_var.get()
        quantum = None
        if algo == "Round Robin":
            q_str = self.quantum_entry.get().strip()
            if not q_str:
                messagebox.showerror("Error", "Time quantum is required for Round Robin.")
                return
            try:
                quantum = int(q_str)
                if quantum <= 0:
                    raise ValueError
            except ValueError:
                messagebox.showerror("Error", "Quantum must be a positive integer.")
                return

        # Run scheduler
        try:
            gantt, metrics, summary = run_scheduler(self.processes, algo, quantum)
        except Exception as e:
            messagebox.showerror("Error", f"Simulation failed: {e}")
            return

        # Update metrics table
        for item in self.metrics_table.get_children():
            self.metrics_table.delete(item)

        for pid, m in metrics.items():
            self.metrics_table.insert(
                "", tk.END,
                values=(pid, m["CT"], m["TAT"], m["WT"], m["RT"])
            )

        text = (
            f"Summary:  Avg WT = {summary['avg_wt']:.2f},  "
            f"Avg TAT = {summary['avg_tat']:.2f},  "
            f"Throughput = {summary['throughput']:.3f} processes/unit time,  "
            f"Total Time = {summary['total_time']}"
        )
        self.summary_label.config(text=text)

        # Draw Gantt chart
        self.draw_gantt(gantt)

    def draw_gantt(self, gantt):
        self.ax.clear()
        self.ax.set_xlabel("Time")
        self.ax.set_ylabel("Process")

        if not gantt:
            self.canvas.draw()
            return

        # Map each PID to a y-position
        pids = [block["pid"] for block in gantt if block["pid"] != "IDLE"]
        unique_pids = list(dict.fromkeys(pids))  # preserve order
        # put IDLE at bottom if present
        if any(block["pid"] == "IDLE" for block in gantt):
            unique_pids.append("IDLE")

        y_positions = {pid: i for i, pid in enumerate(unique_pids)}

        for block in gantt:
            pid = block["pid"]
            start = block["start"]
            end = block["end"]
            y = y_positions[pid]
            width = end - start
            # Draw a bar for each block
            self.ax.barh(y, width, left=start, edgecolor='black')
            # Label in the middle of bar
            self.ax.text(start + width / 2, y, pid, ha='center', va='center', fontsize=8)

        self.ax.set_yticks(list(y_positions.values()))
        self.ax.set_yticklabels(list(y_positions.keys()))
        self.ax.set_xlim(left=0)
        self.ax.invert_yaxis()  # top to bottom

        self.canvas.draw()


if __name__ == "__main__":
    root = tk.Tk()
    app = CPUSchedulerGUI(root)
    root.mainloop()
