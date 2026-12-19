"""Графический интерфейс редактора (tkinter)."""
import tkinter as tk
from tkinter import simpledialog, messagebox, filedialog, ttk
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import renderer as r
from scene import Scene


class MultiInputDialog(simpledialog.Dialog):
    """Диалог с несколькими полями ввода (все значения вводятся сразу)."""

    def __init__(self, parent, title, fields):
        self.fields = fields  # список (label, default)
        super().__init__(parent, title)

    def body(self, master):
        self.entries = []
        for i, (label, default) in enumerate(self.fields):
            tk.Label(master, text=label).grid(
                row=i, column=0, sticky='w', padx=5, pady=3)
            e = tk.Entry(master)
            e.insert(0, str(default))
            e.grid(row=i, column=1, padx=5, pady=3)
            self.entries.append(e)
        return self.entries[0] if self.entries else None

    def buttonbox(self):
        box = tk.Frame(self)
        tk.Button(box, text="OK", width=10,
                  command=self.ok, default=tk.ACTIVE).pack(side=tk.LEFT, padx=5, pady=5)
        tk.Button(box, text="Отмена", width=10,
                  command=self.cancel).pack(side=tk.LEFT, padx=5, pady=5)
        self.bind("<Return>", self.ok)
        self.bind("<Escape>", self.cancel)
        box.pack()

    def validate(self):
        return True

    def apply(self):
        self.result = [e.get() for e in self.entries]


class PolyhedronDialog(simpledialog.Dialog):
    """Выбор типа многогранника и размера / числа сторон."""
    SHAPES = ['Куб', 'Тетраэдр', 'Пирамида']

    def body(self, master):
        tk.Label(master, text="Тип:").grid(row=0, column=0, sticky='w', padx=5, pady=3)
        self.type_var = tk.StringVar(value=self.SHAPES[0])
        cb = ttk.Combobox(master, textvariable=self.type_var,
                          values=self.SHAPES, state='readonly')
        cb.grid(row=0, column=1, padx=5, pady=3)

        tk.Label(master, text="Размер / n:").grid(row=1, column=0, sticky='w', padx=5, pady=3)
        self.param = tk.Entry(master)
        self.param.insert(0, "1")
        self.param.grid(row=1, column=1, padx=5, pady=3)
        return cb

    def validate(self):
        shape, param = self.type_var.get(), self.param.get()
        try:
            if shape == 'Пирамида':
                if int(param) < 3:
                    raise ValueError("n должно быть >= 3")
            else:
                float(param)
        except ValueError as e:
            messagebox.showerror("Ошибка", str(e) or "Введите число")
            return False
        return True

    def apply(self):
        self.result = (self.type_var.get(), self.param.get())


class App:
    def __init__(self, root):
        self.root = root
        root.title("3D Editor")
        root.geometry("1000x700")
        self.scene = Scene()

        self.fig = Figure(figsize=(7, 7))
        self.ax = self.fig.add_subplot(111, projection='3d')

        self.canvas = FigureCanvasTkAgg(self.fig, master=root)
        self.canvas.get_tk_widget().pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        ctrl = tk.Frame(root)
        ctrl.pack(side=tk.RIGHT, fill=tk.Y, padx=5)

        # Три скроллбара: X -> roll, Y -> elev, Z -> azim
        defaults = [0.0, 30.0, -60.0]
        ranges = [(-180, 180), (-90, 90), (-180, 180)]
        labels = ['X (roll)', 'Y (elev)', 'Z (azim)']
        self.rot = []
        for i in range(3):
            v = tk.DoubleVar(value=defaults[i])
            self.rot.append(v)
            f = tk.Frame(ctrl); f.pack(fill=tk.X, pady=2)
            tk.Label(f, text=labels[i]).pack(anchor='w')
            lo, hi = ranges[i]
            tk.Scale(f, from_=lo, to=hi, variable=v,
                     orient='horizontal',
                     command=lambda *_: self.draw()).pack(fill=tk.X)

        tk.Label(ctrl, text="Объекты").pack(pady=(10, 0))
        for text, cmd in [
            ('Добавить точку',             self.ui_add_point),
            ('Добавить отрезок',           self.ui_add_segment),
            ('Плоскость: 3 точки',         self.ui_plane_3pts),
            ('Плоскость: точка + отрезок', self.ui_plane_pt_seg),
            ('Плоскость: параллельная',    self.ui_plane_parallel),
            ('Многогранник…',              self.ui_add_polyhedron),
            ('Сечение',                    self.ui_add_section),
            ('Переместить точку',          self.ui_move_point),
            ('Удалить последний',          self.ui_delete_last),
            ('Сохранить',                  self.ui_save),
            ('Загрузить',                  self.ui_load),
        ]:
            tk.Button(ctrl, text=text, command=cmd).pack(fill=tk.X, pady=1)

        self.draw()

    # ---------- отрисовка ----------
    def draw(self):
        roll, elev, azim = (self.rot[0].get(),
                            self.rot[1].get(),
                            self.rot[2].get())
        r.render(self.scene, self.ax, elev, azim, roll)
        self.canvas.draw()

    # ---------- безопасный запуск ----------
    def safe(self, func):
        try:
            if func() is not False:
                self.draw()
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))

    # ---------- UI-обёртки ----------
    def ui_add_point(self):       self.safe(self._add_point)
    def ui_add_segment(self):     self.safe(self._add_segment)
    def ui_plane_3pts(self):      self.safe(self._plane_3pts)
    def ui_plane_pt_seg(self):    self.safe(self._plane_pt_seg)
    def ui_plane_parallel(self):  self.safe(self._plane_parallel)
    def ui_add_polyhedron(self):  self.safe(self._add_polyhedron)
    def ui_add_section(self):     self.safe(self._add_section)
    def ui_move_point(self):      self.safe(self._move_point)
    def ui_delete_last(self):     self.safe(self._delete_last)
    def ui_save(self):            self.safe(self._save)
    def ui_load(self):            self.safe(self._load)

    # ---------- операции (все поля в одном окне) ----------
    def _add_point(self):
        dlg = MultiInputDialog(self.root, "Новая точка", [
            ("X:", 0.0), ("Y:", 0.0), ("Z:", 0.0)])
        if dlg.result is None:
            return False
        try:
            x, y, z = map(float, dlg.result)
        except ValueError:
            raise ValueError("Координаты должны быть числами")
        self.scene.add_point(x, y, z)

    def _add_segment(self):
        n = len(self.scene.points)
        if n < 2:
            raise ValueError("Нужно минимум 2 точки")
        dlg = MultiInputDialog(self.root, "Новый отрезок", [
            (f"Точка 1 (0..{n - 1}):", 0),
            (f"Точка 2 (0..{n - 1}):", 1)])
        if dlg.result is None:
            return False
        try:
            i, j = map(int, dlg.result)
        except ValueError:
            raise ValueError("Индексы должны быть целыми числами")
        self.scene.add_segment(i, j)

    def _plane_3pts(self):
        n = len(self.scene.points)
        if n < 3:
            raise ValueError("Нужно минимум 3 точки")
        dlg = MultiInputDialog(self.root, "Плоскость через 3 точки", [
            (f"Точка 1 (0..{n - 1}):", 0),
            (f"Точка 2 (0..{n - 1}):", 1),
            (f"Точка 3 (0..{n - 1}):", 2)])
        if dlg.result is None:
            return False
        try:
            i1, i2, i3 = map(int, dlg.result)
        except ValueError:
            raise ValueError("Индексы должны быть целыми числами")
        self.scene.add_plane_3pts(i1, i2, i3)

    def _plane_pt_seg(self):
        if not self.scene.points or not self.scene.segments:
            raise ValueError("Нужна точка и отрезок")
        dlg = MultiInputDialog(self.root, "Плоскость: точка + отрезок", [
            (f"Точка (0..{len(self.scene.points) - 1}):", 0),
            (f"Отрезок (0..{len(self.scene.segments) - 1}):", 0)])
        if dlg.result is None:
            return False
        try:
            i, s = map(int, dlg.result)
        except ValueError:
            raise ValueError("Индексы должны быть целыми числами")
        self.scene.add_plane_pt_seg(i, s)

    def _plane_parallel(self):
        if not self.scene.planes or not self.scene.points:
            raise ValueError("Нужна плоскость и точка")
        dlg = MultiInputDialog(self.root, "Плоскость параллельная", [
            (f"Базовая плоскость (0..{len(self.scene.planes) - 1}):", 0),
            (f"Точка (0..{len(self.scene.points) - 1}):", 0)])
        if dlg.result is None:
            return False
        try:
            p, i = map(int, dlg.result)
        except ValueError:
            raise ValueError("Индексы должны быть целыми числами")
        self.scene.add_plane_parallel(p, i)

    def _add_polyhedron(self):
        dlg = PolyhedronDialog(self.root)
        if dlg.result is None:
            return False
        shape, param = dlg.result
        if shape == 'Куб':
            self.scene.add_cube(float(param))
        elif shape == 'Тетраэдр':
            self.scene.add_tetrahedron(float(param))
        elif shape == 'Пирамида':
            self.scene.add_pyramid(int(param))

    def _add_section(self):
        if not self.scene.planes or not self.scene.polyhedra:
            raise ValueError("Нужны плоскость и многогранник")
        dlg = MultiInputDialog(self.root, "Сечение", [
            (f"Плоскость (0..{len(self.scene.planes) - 1}):", 0),
            (f"Многогранник (0..{len(self.scene.polyhedra) - 1}):", 0)])
        if dlg.result is None:
            return False
        try:
            p, h = map(int, dlg.result)
        except ValueError:
            raise ValueError("Индексы должны быть целыми числами")
        self.scene.add_section(p, h)

    def _move_point(self):
        n = len(self.scene.points)
        if n == 0:
            raise ValueError("Нет точек")
        dlg = MultiInputDialog(self.root, "Переместить точку", [
            (f"Точка (0..{n - 1}):", 0),
            ("X:", 0.0), ("Y:", 0.0), ("Z:", 0.0)])
        if dlg.result is None:
            return False
        try:
            i = int(dlg.result[0])
            x, y, z = map(float, dlg.result[1:4])
        except ValueError:
            raise ValueError("Введите числа корректно")
        self.scene.move_point(i, x, y, z)

    def _delete_last(self):
        if not self.scene.delete_last():
            raise ValueError("Сцена пуста")

    def _save(self):
        fn = filedialog.asksaveasfilename(
            defaultextension='.json',
            filetypes=[('JSON', '*.json')])
        if fn:
            self.scene.save(fn)

    def _load(self):
        fn = filedialog.askopenfilename(filetypes=[('JSON', '*.json')])
        if fn:
            self.scene = Scene.load(fn)


def launch_gui():
    root = tk.Tk()
    App(root)
    root.mainloop()
