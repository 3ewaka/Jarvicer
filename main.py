import json
import queue
import re
import threading
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

from core.config import LOGO_ICO, VERSION, WORKFLOWS_DIR
from core.engine import Jarvicer
from core.plugin_manager import ACTIONS, load_plugins
from workflows.WorkflowLoader import load_all

EDITOR_FIELDS = {
    "open_app": {
        "path": ("Путь к программе", "text"),
        "as_admin": ("От имени администратора", "bool"),
    },
    "open_url": {
        "url": ("Ссылка", "text"),
        "browser": ("Путь к браузеру (опц.)", "text"),
    },
    "wait": {
        "time": ("Секунды", "text"),
    },
}

OPTIONAL_FIELDS = {"browser"}


COLOR_BG = "#14142e"
COLOR_NEON = "#00e5ff"
COLOR_ACCENT = "#8b5cf6"
COLOR_TEXT = "#a5f3fc"
COLOR_MUTED = "#64748b"
COLOR_PANEL = "#1c1c3a"
COLOR_LETTERS = "#4d9fff"


def slugify(name):
    slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", name.lower()).strip("_")
    return slug or "node"


def to_number(value):
    if isinstance(value, (int, float)):
        return value
    try:
        return int(value)
    except ValueError:
        try:
            return float(value)
        except ValueError:
            return value


class JarvicerApp:
    def __init__(self):
        load_plugins()

        self.window = tk.Tk()
        self.window.title("Jarvicer")
        self.window.geometry("700x500")
        self.window.configure(bg=COLOR_BG)
        self.window.attributes("-alpha", 0.93)
        if LOGO_ICO.exists():
            self.window.iconbitmap(str(LOGO_ICO))

        self.log_queue = queue.Queue()
        self.workflows = load_all(WORKFLOWS_DIR)

        self.build_ui()

        self.window.after(100, self.flush_logs)
        self.window.mainloop()

    def build_ui(self):
        container = tk.Frame(
            self.window,
            bg=COLOR_BG,
            highlightbackground=COLOR_NEON,
            highlightcolor=COLOR_NEON,
            highlightthickness=3
        )
        container.pack(fill="both", expand=True, padx=3, pady=3)

        title_bar = tk.Frame(container, bg=COLOR_BG)
        title_bar.pack(pady=(18, 4))

        logo_canvas = tk.Canvas(
            title_bar,
            width=52,
            height=52,
            bg=COLOR_BG,
            highlightthickness=0
        )
        logo_canvas.pack(side="left", padx=(0, 10))
        logo_canvas.create_oval(3, 3, 49, 49, outline=COLOR_NEON, width=3, fill=COLOR_BG)
        logo_canvas.create_text(26, 26, text="Jvr", fill=COLOR_LETTERS, font=("Segoe UI", 13, "bold"))

        title = tk.Label(
            title_bar,
            text="Jarvicer",
            font=("Segoe UI", 26, "bold"),
            bg=COLOR_BG,
            fg=COLOR_NEON
        )
        title.pack(side="left")

        status = tk.Label(
            container,
            text="Выберите узел или создайте новый",
            font=("Segoe UI", 11),
            bg=COLOR_BG,
            fg=COLOR_TEXT
        )
        status.pack()

        list_frame = tk.Frame(container, bg=COLOR_BG)
        list_frame.pack(pady=10, fill="both", expand=True)

        toolbar = tk.Frame(list_frame, bg=COLOR_BG)
        toolbar.pack(fill="x", padx=(20, 20))

        add_button = tk.Button(
            toolbar,
            text="+",
            width=3,
            command=self.open_editor,
            bg=COLOR_PANEL,
            fg=COLOR_NEON,
            activebackground=COLOR_NEON,
            activeforeground=COLOR_BG,
            relief="flat",
            cursor="hand2"
        )
        add_button.pack(side="left")

        delete_button = tk.Button(
            toolbar,
            text="-",
            width=3,
            command=self.delete_selected,
            bg=COLOR_PANEL,
            fg=COLOR_NEON,
            activebackground=COLOR_NEON,
            activeforeground=COLOR_BG,
            relief="flat",
            cursor="hand2"
        )
        delete_button.pack(side="left", padx=(4, 0))

        edit_button = tk.Button(
            toolbar,
            text="\u270e",
            width=3,
            command=self.edit_selected,
            bg=COLOR_PANEL,
            fg=COLOR_NEON,
            activebackground=COLOR_NEON,
            activeforeground=COLOR_BG,
            relief="flat",
            cursor="hand2"
        )
        edit_button.pack(side="left", padx=(4, 0))

        panel_button = tk.Button(
            toolbar,
            text="Свернуть в панель",
            command=self.show_panel,
            bg=COLOR_PANEL,
            fg=COLOR_NEON,
            activebackground=COLOR_NEON,
            activeforeground=COLOR_BG,
            relief="flat",
            cursor="hand2"
        )
        panel_button.pack(side="right")

        self.workflow_list = tk.Listbox(
            list_frame,
            height=6,
            width=60,
            bg=COLOR_PANEL,
            fg=COLOR_TEXT,
            selectbackground=COLOR_ACCENT,
            selectforeground="#ffffff",
            highlightthickness=0,
            relief="flat",
            font=("Segoe UI", 10)
        )
        self.workflow_list.pack(side="left", fill="both", expand=True, padx=(20, 5))
        self.workflow_list.bind("<Double-1>", lambda e: self.edit_selected())

        self.refresh_list()

        run_button = tk.Button(
            container,
            text="Запустить сценарий",
            width=25,
            height=2,
            command=self.run_selected,
            bg=COLOR_NEON,
            fg=COLOR_BG,
            activebackground=COLOR_ACCENT,
            activeforeground="#ffffff",
            relief="flat",
            cursor="hand2",
            font=("Segoe UI", 11, "bold")
        )
        run_button.pack(pady=10)
        self.run_button = run_button

        self.logs = tk.Text(
            container,
            height=10,
            width=70,
            state=tk.DISABLED,
            bg=COLOR_PANEL,
            fg=COLOR_TEXT,
            insertbackground=COLOR_NEON,
            highlightthickness=0,
            relief="flat",
            font=("Consolas", 10)
        )
        self.logs.pack(pady=10)

        footer = tk.Frame(container, bg=COLOR_BG)
        footer.pack(side="bottom", fill="x", pady=(0, 6))

        author_label = tk.Label(
            footer,
            text="by wanawhye",
            font=("Segoe UI", 8),
            fg=COLOR_MUTED,
            bg=COLOR_BG
        )
        author_label.pack(side="right", padx=(0, 8))

        version_badge = tk.Label(
            footer,
            text=f"v{VERSION}",
            font=("Segoe UI", 9, "bold"),
            bg=COLOR_NEON,
            fg=COLOR_BG,
            padx=8,
            pady=2
        )
        version_badge.pack(side="right", padx=(0, 15))

        self.log("Jarvicer запущен...")
        self.log("Ядро успешно загружено.")
        self.log("Ожидание команды...")

    def refresh_list(self):
        self.workflows = load_all(WORKFLOWS_DIR)
        self.workflow_list.delete(0, tk.END)
        for workflow in self.workflows:
            self.workflow_list.insert(tk.END, workflow.name)

    def selected_workflow(self):
        selection = self.workflow_list.curselection()
        if selection:
            return self.workflows[selection[0]]
        return None

    def delete_selected(self):
        workflow = self.selected_workflow()
        if not workflow:
            self.log("Выберите узел для удаления")
            return

        if not messagebox.askyesno("Jarvicer", f"Удалить узел «{workflow.name}»?"):
            return

        Path(workflow.path).unlink()
        self.log(f"Узел удалён: {workflow.name}")
        self.refresh_list()

    def edit_selected(self):
        workflow = self.selected_workflow()
        if not workflow:
            self.log("Выберите узел для редактирования")
            return
        self.open_editor(workflow)

    def log(self, message):
        self.log_queue.put(message)

    def flush_logs(self):
        try:
            while True:
                message = self.log_queue.get_nowait()
                self.logs.configure(state=tk.NORMAL)
                self.logs.insert(tk.END, message + "\n")
                self.logs.see(tk.END)
                self.logs.configure(state=tk.DISABLED)
        except queue.Empty:
            pass
        self.window.after(100, self.flush_logs)

    def launch_workflow(self, workflow, on_done=None):
        self.log(f"Запуск: {workflow.name}")
        engine = Jarvicer(on_log=self.log)

        def worker():
            engine.run_workflow(workflow)
            if on_done:
                self.window.after(0, on_done)

        threading.Thread(target=worker, daemon=True).start()

    def run_selected(self):
        workflow = self.selected_workflow()
        if not workflow:
            self.log("Выберите сценарий из списка")
            return

        self.run_button.configure(state=tk.DISABLED)
        self.launch_workflow(
            workflow,
            on_done=lambda: self.run_button.configure(state=tk.NORMAL)
        )

    def show_panel(self):
        self.window.withdraw()

        self.panel = tk.Toplevel(self.window)
        self.panel.overrideredirect(True)
        self.panel.attributes("-topmost", True)

        width, height = 150, 40
        screen_w = self.panel.winfo_screenwidth()
        screen_h = self.panel.winfo_screenheight()
        self.panel.geometry(f"{width}x{height}+{screen_w - width - 20}+{screen_h - height - 80}")

        panel_label = tk.Label(
            self.panel,
            text="Jarvicer",
            font=("Segoe UI", 10, "bold"),
            fg=COLOR_NEON,
            bg=COLOR_PANEL,
            cursor="hand2"
        )
        panel_label.pack(fill="both", expand=True)

        panel_label.bind("<Button-1>", lambda e: self.show_panel_menu(e))
        self.panel.bind("<Button-1>", lambda e: self.show_panel_menu(e))

        self.panel.bind("<B1-Motion>", lambda e: self.drag_panel(e))
        panel_label.bind("<B1-Motion>", lambda e: self.drag_panel(e))

    def drag_panel(self, event):
        x = self.panel.winfo_x() + event.x
        y = self.panel.winfo_y() + event.y
        self.panel.geometry(f"+{x}+{y}")

    def show_panel_menu(self, event=None):
        menu = tk.Menu(self.panel, tearoff=0)

        for workflow in load_all(WORKFLOWS_DIR):
            menu.add_command(
                label=workflow.name,
                command=lambda wf=workflow: self.launch_workflow(wf)
            )

        menu.add_separator()
        menu.add_command(label="Развернуть Jarvicer", command=self.restore_window)

        x = event.x_root if event else self.panel.winfo_pointerx()
        y = event.y_root if event else self.panel.winfo_pointery()
        menu.tk_popup(x, y)

    def restore_window(self):
        if hasattr(self, "panel"):
            self.panel.destroy()
        self.window.deiconify()

    def open_editor(self, workflow=None):
        editor = tk.Toplevel(self.window)
        editor.title("Редактировать узел" if workflow else "Создать узел")
        editor.geometry("520x460")
        editor.transient(self.window)
        editor.configure(bg=COLOR_BG)
        if LOGO_ICO.exists():
            editor.iconbitmap(str(LOGO_ICO))

        tk.Label(
            editor,
            text="Название узла",
            font=("Segoe UI", 11, "bold"),
            bg=COLOR_BG,
            fg=COLOR_NEON
        ).pack(pady=(12, 2))
        name_var = tk.StringVar(value=workflow.name if workflow else "")
        tk.Entry(
            editor,
            textvariable=name_var,
            width=45,
            bg=COLOR_PANEL,
            fg=COLOR_TEXT,
            insertbackground=COLOR_NEON,
            relief="flat"
        ).pack()

        tk.Label(
            editor,
            text="Шаги",
            font=("Segoe UI", 11, "bold"),
            bg=COLOR_BG,
            fg=COLOR_NEON
        ).pack(pady=(12, 2))
        steps_list = tk.Listbox(
            editor,
            height=7,
            width=70,
            bg=COLOR_PANEL,
            fg=COLOR_TEXT,
            selectbackground=COLOR_ACCENT,
            selectforeground="#ffffff",
            highlightthickness=0,
            relief="flat",
            font=("Segoe UI", 10)
        )
        steps_list.pack(fill="both", expand=True, padx=15)

        steps = [dict(step) for step in workflow.steps] if workflow else []
        editing_index = None

        def describe_step(step):
            parts = []
            if step.get("delay"):
                parts.append(f"пауза {step['delay']}с")
            parts.append(step["action"])
            parts.extend(f"{k}={v}" for k, v in step.items() if k not in ("action", "delay"))
            return " | ".join(parts)

        def update_steps_list():
            steps_list.delete(0, tk.END)
            for step in steps:
                steps_list.insert(tk.END, describe_step(step))

        def rebuild_params():
            for widget in params_frame.winfo_children():
                widget.destroy()

            action = action_var.get()
            self.param_vars = {}
            self.param_var_types = {}

            for key, (label, kind) in EDITOR_FIELDS.get(action, {}).items():
                row = tk.Frame(params_frame, bg=COLOR_BG)
                row.pack(fill="x", pady=2)

                if kind == "bool":
                    var = tk.BooleanVar()
                    tk.Checkbutton(
                        row,
                        text=label,
                        variable=var,
                        bg=COLOR_BG,
                        fg=COLOR_TEXT,
                        activebackground=COLOR_BG,
                        activeforeground=COLOR_TEXT,
                        selectcolor=COLOR_PANEL,
                        highlightthickness=0
                    ).pack(side="left")
                else:
                    tk.Label(
                        row,
                        text=f"{label}:",
                        width=18,
                        anchor="w",
                        bg=COLOR_BG,
                        fg=COLOR_TEXT
                    ).pack(side="left")
                    var = tk.StringVar()
                    tk.Entry(
                        row,
                        textvariable=var,
                        width=30,
                        bg=COLOR_PANEL,
                        fg=COLOR_TEXT,
                        insertbackground=COLOR_NEON,
                        relief="flat"
                    ).pack(side="left")

                self.param_vars[key] = var
                self.param_var_types[key] = kind

            if action == "wait" and "time" in self.param_vars:
                self.param_vars["time"].set("1")

        def set_form_mode(step=None, index=None):
            nonlocal editing_index
            editing_index = index
            if step:
                action_var.set(step["action"])
                rebuild_params()
                for key, var in self.param_vars.items():
                    if key in step:
                        if self.param_var_types[key] == "bool":
                            var.set(bool(step[key]))
                        else:
                            var.set(str(step[key]))
                delay_var.set(str(step.get("delay", "")) if step.get("delay") else "")
                steps_list.selection_clear(0, tk.END)
                if index is not None:
                    steps_list.selection_set(index)
            add_button.configure(
                text="Обновить шаг" if step else "+ шаг"
            )

        def clear_form():
            set_form_mode()

        def load_selected_step():
            selection = steps_list.curselection()
            if selection:
                set_form_mode(steps[selection[0]], selection[0])

        add_section = tk.Frame(editor, bg=COLOR_BG)
        add_section.pack(fill="x", padx=15, pady=(10, 5))

        action_var = tk.StringVar(value="open_app")
        action_combo = ttk.Combobox(
            add_section,
            textvariable=action_var,
            values=list(ACTIONS.keys()),
            state="readonly",
            width=12
        )
        action_combo.grid(row=0, column=0, padx=5)
        action_combo.bind("<<ComboboxSelected>>", lambda e: rebuild_params())

        params_frame = tk.Frame(add_section)
        params_frame.grid(row=0, column=1, sticky="w")

        add_button = tk.Button(
            add_section,
            text="+ шаг",
            width=12,
            command=lambda: add_or_update_step(),
            bg=COLOR_PANEL,
            fg=COLOR_NEON,
            activebackground=COLOR_NEON,
            activeforeground=COLOR_BG,
            relief="flat",
            cursor="hand2"
        )
        add_button.grid(row=0, column=2, padx=5)

        delay_row = tk.Frame(editor, bg=COLOR_BG)
        delay_row.pack(fill="x", padx=15, pady=(0, 5))
        tk.Label(
            delay_row,
            text="Пауза перед шагом (сек):",
            width=20,
            anchor="w",
            bg=COLOR_BG,
            fg=COLOR_TEXT
        ).pack(side="left")
        delay_var = tk.StringVar()
        tk.Entry(
            delay_row,
            textvariable=delay_var,
            width=10,
            bg=COLOR_PANEL,
            fg=COLOR_TEXT,
            insertbackground=COLOR_NEON,
            relief="flat"
        ).pack(side="left")

        def collect_step():
            action = action_var.get()
            params = {}
            for key, var in self.param_vars.items():
                if self.param_var_types[key] == "bool":
                    params[key] = bool(var.get())
                    continue

                value = var.get().strip()
                if not value:
                    if key not in OPTIONAL_FIELDS:
                        messagebox.showwarning("Jarvicer", f"Заполните поле: {key}")
                        return None
                    continue
                params[key] = to_number(value)

            delay_value = delay_var.get().strip()
            if delay_value:
                delay = to_number(delay_value)
                if delay > 0:
                    params["delay"] = delay

            return {"action": action, **params}

        def add_or_update_step():
            step = collect_step()
            if step is None:
                return

            if editing_index is not None:
                steps[editing_index] = step
                clear_form()
            else:
                steps.append(step)
                clear_form()

            update_steps_list()

        def remove_step():
            selection = steps_list.curselection()
            if selection:
                del steps[selection[0]]
                clear_form()
                update_steps_list()

        steps_list.bind("<<ListboxSelect>>", lambda e: load_selected_step())

        tk.Button(
            editor,
            text="Удалить шаг",
            command=remove_step,
            bg=COLOR_PANEL,
            fg=COLOR_NEON,
            activebackground=COLOR_NEON,
            activeforeground=COLOR_BG,
            relief="flat",
            cursor="hand2"
        ).pack(pady=2)

        buttons = tk.Frame(editor, bg=COLOR_BG)
        buttons.pack(pady=10)

        def save():
            name = name_var.get().strip()
            if not name:
                messagebox.showwarning("Jarvicer", "Введите название узла")
                return
            if not steps:
                messagebox.showwarning("Jarvicer", "Добавьте хотя бы один шаг")
                return

            data = {
                "name": name,
                "steps": steps,
            }
            file_path = WORKFLOWS_DIR / f"{slugify(name)}.json"
            with open(file_path, "w", encoding="utf-8") as file:
                json.dump(data, file, ensure_ascii=False, indent=4)

            if workflow and Path(workflow.path) != file_path:
                Path(workflow.path).unlink()

            self.log(f"Узел сохранён: {name}")
            self.refresh_list()
            editor.destroy()

        tk.Button(
            buttons,
            text="Сохранить узел",
            width=15,
            command=save,
            bg=COLOR_NEON,
            fg=COLOR_BG,
            activebackground=COLOR_ACCENT,
            activeforeground="#ffffff",
            relief="flat",
            cursor="hand2"
        ).pack(side="left", padx=5)
        tk.Button(
            buttons,
            text="Отмена",
            width=10,
            command=editor.destroy,
            bg=COLOR_PANEL,
            fg=COLOR_NEON,
            activebackground=COLOR_NEON,
            activeforeground=COLOR_BG,
            relief="flat",
            cursor="hand2"
        ).pack(side="left", padx=5)

        update_steps_list()
        rebuild_params()


if __name__ == "__main__":
    JarvicerApp()
