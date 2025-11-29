import tkinter as tk
from tkinter import messagebox, ttk
import random
import time
import datetime
import json
import os


class SchulteGridApp:
    def __init__(self, root):
        self.root = root
        self.root.title("舒尔特方格训练 ")
        self.root.geometry("450x650")
        self.root.configure(bg="#f8fafc")

        # --- 状态变量 ---
        self.grid_size = tk.IntVar(value=5)  # 默认 5x5
        self.difficulty_mode = tk.StringVar(value="easy")  # easy (高亮), hard (无痕)
        self.game_state = "ready"  # ready, playing, won
        self.start_time = 0
        self.timer_id = None
        self.next_number = 1
        self.buttons = []
        self.records_file = "schulte_records.json"

        # 加载记录
        self.records = self.load_records()

        # --- 界面布局 ---
        self.setup_ui()
        self.reset_game()

    def setup_ui(self):
        # 1. 顶部控制区
        control_frame = tk.Frame(self.root, bg="#ffffff", pady=10, padx=10)
        control_frame.pack(fill="x", padx=15, pady=15)

        # 标题
        tk.Label(control_frame, text="舒尔特方格", font=("Microsoft YaHei", 16, "bold"), bg="#ffffff",
                 fg="#0f172a").pack(pady=(0, 10))

        # 选项区域
        options_frame = tk.Frame(control_frame, bg="#ffffff")
        options_frame.pack(fill="x")

        # 方格大小选择
        size_frame = tk.LabelFrame(options_frame, text="方格数量", bg="#ffffff", fg="#64748b")
        size_frame.pack(side="left", padx=5)

        for size in [4, 5, 6]:
            rb = tk.Radiobutton(
                size_frame, text=f"{size}x{size}", variable=self.grid_size, value=size,
                command=self.on_settings_change, bg="#ffffff", selectcolor="#ffffff"
            )
            rb.pack(side="left", padx=2)

        # 难度选择
        diff_frame = tk.LabelFrame(options_frame, text="难度模式", bg="#ffffff", fg="#64748b")
        diff_frame.pack(side="right", padx=5)

        tk.Radiobutton(diff_frame, text="高亮", variable=self.difficulty_mode, value="easy", bg="#ffffff").pack(
            side="left")
        tk.Radiobutton(diff_frame, text="无痕", variable=self.difficulty_mode, value="hard", bg="#ffffff").pack(
            side="right")

        # 2. 计时器与按钮区
        timer_frame = tk.Frame(self.root, bg="#f8fafc")
        timer_frame.pack(fill="x", padx=20, pady=(0, 10))

        self.time_label = tk.Label(timer_frame, text="0.00", font=("Consolas", 24, "bold"), bg="#f8fafc", fg="#334155")
        self.time_label.pack(side="left")

        tk.Label(timer_frame, text="秒", font=("Microsoft YaHei", 10), bg="#f8fafc", fg="#64748b").pack(side="left",
                                                                                                        pady=(10, 0))

        self.action_btn = tk.Button(
            timer_frame, text="开始", command=self.toggle_game,
            font=("Microsoft YaHei", 10, "bold"), bg="#2563eb", fg="white",
            relief="flat", padx=15, pady=5, cursor="hand2"
        )
        self.action_btn.pack(side="right")

        # 3. 游戏网格区
        self.grid_container = tk.Frame(self.root, bg="#e2e8f0", padx=5, pady=5)
        self.grid_container.pack(padx=20, pady=10)

        # 4. 提示信息
        self.info_label = tk.Label(self.root, text="点击 '1' 或 '开始' 启动", bg="#f8fafc", fg="#64748b",
                                   font=("Microsoft YaHei", 10))
        self.info_label.pack(pady=5)

        # 5. 简单记录显示
        history_frame = tk.Frame(self.root, bg="#f8fafc")
        history_frame.pack(fill="both", expand=True, padx=20, pady=10)

        header = tk.Frame(history_frame, bg="#f8fafc")
        header.pack(fill="x")
        tk.Label(header, text="最近记录", font=("Microsoft YaHei", 10, "bold"), bg="#f8fafc").pack(side="left")
        tk.Button(header, text="清空", command=self.clear_records, font=("Microsoft YaHei", 8), fg="red", relief="flat",
                  bg="#f8fafc").pack(side="right")

        # 列表
        self.tree = ttk.Treeview(history_frame, columns=("time", "mode", "score"), show="headings", height=5)
        self.tree.heading("time", text="时间")
        self.tree.heading("mode", text="模式")
        self.tree.heading("score", text="耗时(秒)")
        self.tree.column("time", width=120)
        self.tree.column("mode", width=80)
        self.tree.column("score", width=80)
        self.tree.pack(fill="both", expand=True)

        self.update_history_view()

    def on_settings_change(self):
        self.reset_game(reshuffle=True)

    def generate_grid(self):
        # 清除旧按钮
        for widget in self.grid_container.winfo_children():
            widget.destroy()

        size = self.grid_size.get()
        nums = list(range(1, size * size + 1))
        random.shuffle(nums)

        self.buttons = {}  # Map number to button widget

        # 动态调整按钮大小以适应窗口
        btn_size = 60 if size == 4 else (50 if size == 5 else 45)
        font_size = 18 if size < 6 else 14

        for idx, num in enumerate(nums):
            row = idx // size
            col = idx % size

            btn = tk.Button(
                self.grid_container,
                text=str(num),
                font=("Arial", font_size, "bold"),
                width=4, height=2,
                bg="white", relief="raised",
                command=lambda n=num: self.on_cell_click(n)
            )
            # 使用 grid 布局
            btn.grid(row=row, column=col, padx=2, pady=2, sticky="nsew")
            self.buttons[num] = btn

    def reset_game(self, reshuffle=True):
        self.stop_timer()
        self.game_state = "ready"
        self.start_time = 0
        self.next_number = 1
        self.time_label.config(text="0.00")
        self.action_btn.config(text="开始", bg="#2563eb")  # Blue
        self.info_label.config(text="点击 '1' 或 '开始' 启动", fg="#64748b")

        if reshuffle:
            self.generate_grid()
        else:
            # 仅仅恢复样式
            for num, btn in self.buttons.items():
                btn.config(bg="white", state="normal", relief="raised")

    def toggle_game(self):
        if self.game_state == "playing":
            self.reset_game(reshuffle=True)
        else:
            self.start_game()

    def start_game(self):
        self.game_state = "playing"
        self.start_time = time.time()
        self.action_btn.config(text="重置", bg="#64748b")  # Grey
        self.info_label.config(text=f"当前寻找: {self.next_number}", fg="#2563eb")
        self.update_timer()

    def update_timer(self):
        if self.game_state == "playing":
            elapsed = time.time() - self.start_time
            self.time_label.config(text=f"{elapsed:.2f}")
            self.timer_id = self.root.after(50, self.update_timer)

    def stop_timer(self):
        if self.timer_id:
            self.root.after_cancel(self.timer_id)
            self.timer_id = None

    def on_cell_click(self, number):
        # 1. 如果未开始且点击了 1 -> 自动开始
        if self.game_state == "ready":
            if number == 1:
                self.start_game()
                # 命中逻辑继续往下走
            else:
                return  # 还没开始点错没反应

        # 2. 游戏进行中
        if self.game_state == "playing":
            if number == self.next_number:
                # 正确点击
                btn = self.buttons[number]

                # 样式处理
                if self.difficulty_mode.get() == "easy":
                    btn.config(bg="#dcfce7", fg="#166534")  # Green highlight

                # 检查胜利
                max_num = self.grid_size.get() ** 2
                if number == max_num:
                    self.game_won()
                else:
                    self.next_number += 1
                    self.info_label.config(text=f"当前寻找: {self.next_number}")
            else:
                # 错误点击 (简单闪烁效果)
                # Tkinter 动画比较麻烦，这里简单 print 或 改变背景一下
                pass

    def game_won(self):
        self.game_state = "won"
        self.stop_timer()
        final_time = float(self.time_label.cget("text"))

        # 记录
        self.save_record(final_time)
        self.update_history_view()

        # 弹窗
        messagebox.showinfo("挑战成功！", f"用时: {final_time} 秒\n模式: {self.grid_size.get()}x{self.grid_size.get()}")
        self.action_btn.config(text="再来一局", bg="#2563eb")

    # --- 数据持久化 ---
    def load_records(self):
        if os.path.exists(self.records_file):
            try:
                with open(self.records_file, "r", encoding="utf-8") as f:
                    return json.load(f)
            except:
                return []
        return []

    def save_record(self, time_score):
        record = {
            "date": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
            "size": f"{self.grid_size.get()}x{self.grid_size.get()}",
            "mode": "高亮" if self.difficulty_mode.get() == "easy" else "无痕",
            "time": time_score
        }
        self.records.insert(0, record)  # 插到最前
        try:
            with open(self.records_file, "w", encoding="utf-8") as f:
                json.dump(self.records, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"Save error: {e}")

    def clear_records(self):
        if messagebox.askyesno("确认", "确定清空所有记录吗？"):
            self.records = []
            if os.path.exists(self.records_file):
                os.remove(self.records_file)
            self.update_history_view()

    def update_history_view(self):
        # 清空列表
        for item in self.tree.get_children():
            self.tree.delete(item)

        # 重新填充 (只显示最近 50 条)
        for rec in self.records[:50]:
            self.tree.insert("", "end",
                             values=(rec.get("date"), f"{rec.get('size')} {rec.get('mode')}", rec.get("time")))


if __name__ == "__main__":
    root = tk.Tk()
    app = SchulteGridApp(root)
    root.mainloop()