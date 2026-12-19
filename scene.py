import json
import math
import numpy as np
import geometry as g


class Scene:
    def __init__(self):
        self.points = []       # [[x, y, z], ...]
        self.segments = []     # [(i, j), ...]
        self.planes = []       # [{'type': ..., 'n': [...], 'd': float, ...}, ...]
        self.polyhedra = []    # [{'vertex_indices': [...], 'faces': [[...]]}, ...]
        self.sections = []     # [[[x, y, z], ...], ...]

    # точки
    def add_point(self, x, y, z):
        self.points.append([float(x), float(y), float(z)])
        return len(self.points) - 1

    # отрезки
    def add_segment(self, i, j):
        self._check_idx(i, len(self.points), "точки")
        self._check_idx(j, len(self.points), "точки")
        if i == j:
            raise ValueError("Отрезок не может соединять точку саму с собой")
        self.segments.append((i, j))
        return len(self.segments) - 1

    # плоскости
    def add_plane_3pts(self, i1, i2, i3):
        for i in (i1, i2, i3):
            self._check_idx(i, len(self.points), "точки")
        n, d = g.plane_from_3points(self.points[i1], self.points[i2], self.points[i3])
        self.planes.append({'type': 'by3pts', 'indices': [i1, i2, i3],
                            'n': n.tolist(), 'd': d})
        return len(self.planes) - 1

    def add_plane_pt_seg(self, i, seg_idx):
        self._check_idx(i, len(self.points), "точки")
        self._check_idx(seg_idx, len(self.segments), "отрезка")
        a, b = self.segments[seg_idx]
        n, d = g.plane_from_point_segment(self.points[i],
                                          self.points[a], self.points[b])
        self.planes.append({'type': 'byptseg', 'point': i, 'segment': seg_idx,
                            'n': n.tolist(), 'd': d})
        return len(self.planes) - 1

    def add_plane_parallel(self, plane_idx, point_idx):
        self._check_idx(plane_idx, len(self.planes), "плоскости")
        self._check_idx(point_idx, len(self.points), "точки")
        n = np.array(self.planes[plane_idx]['n'])
        d = float(np.dot(n, np.array(self.points[point_idx])))
        self.planes.append({'type': 'parallel', 'base': plane_idx,
                            'point': point_idx, 'n': n.tolist(), 'd': d})
        return len(self.planes) - 1

    # многогранники
    def add_cube(self, size=1.0):
        s = float(size)
        verts = [[-s, -s, -s], [s, -s, -s], [s, s, -s], [-s, s, -s],
                 [-s, -s,  s], [s, -s,  s], [s, s,  s], [-s, s,  s]]
        faces = [[0, 1, 2, 3], [4, 5, 6, 7], [0, 1, 5, 4],
                 [2, 3, 7, 6], [0, 3, 7, 4], [1, 2, 6, 5]]
        return self.add_polyhedron(verts, faces)

    def add_tetrahedron(self, size=1.0):
        s = float(size)
        verts = [[ s,  s,  s], [ s, -s, -s], [-s,  s, -s], [-s, -s,  s]]
        faces = [[0, 1, 2], [0, 3, 1], [0, 2, 3], [1, 3, 2]]
        return self.add_polyhedron(verts, faces)

    def add_pyramid(self, n=4, radius=1.0, height=2.0):
        n = int(n)
        if n < 3:
            raise ValueError("n должно быть >= 3")
        r, h = float(radius), float(height)
        verts = []
        for k in range(n):
            a = 2 * math.pi * k / n
            verts.append([r * math.cos(a), r * math.sin(a), 0.0])
        verts.append([0.0, 0.0, h])
        apex = n
        faces = [list(range(n))]
        for k in range(n):
            k2 = (k + 1) % n
            faces.append([k, k2, apex])
        return self.add_polyhedron(verts, faces)

    def add_polyhedron(self, vertices, faces):
        if len(vertices) < 4:
            raise ValueError("Многогранник должен иметь минимум 4 вершины")
        if not faces:
            raise ValueError("Нужно указать хотя бы одну грань")
        for f in faces:
            if len(f) < 3:
                raise ValueError("Грань должна иметь минимум 3 вершины")
            for i in f:
                if not (0 <= i < len(vertices)):
                    raise ValueError(
                        f"Индекс вершины {i} вне диапазона "
                        f"(0..{len(vertices) - 1})")
        start = len(self.points)
        self.points.extend([[float(c) for c in v] for v in vertices])
        self.polyhedra.append({
            'vertex_indices': list(range(start, start + len(vertices))),
            'faces': [list(f) for f in faces],
        })
        return len(self.polyhedra) - 1

    # сечения
    def add_section(self, plane_idx, polyhedron_idx):
        self._check_idx(plane_idx, len(self.planes), "плоскости")
        self._check_idx(polyhedron_idx, len(self.polyhedra), "многогранника")
        ph = self.polyhedra[polyhedron_idx]
        verts = np.array([self.points[i] for i in ph['vertex_indices']])
        plane = (np.array(self.planes[plane_idx]['n']),
                 self.planes[plane_idx]['d'])
        poly = g.section_plane_polyhedron(plane, verts, ph['faces'])
        if poly is None:
            raise ValueError("Плоскость не пересекает многогранник")
        self.sections.append(poly.tolist())
        return len(self.sections) - 1

    # перемещение/удаление
    def move_point(self, i, x, y, z):
        self._check_idx(i, len(self.points), "точки")
        self.points[i] = [float(x), float(y), float(z)]
        self._refresh_planes()

    def _refresh_planes(self):
        """Пересчитать нормали после движения точек"""
        for p in self.planes:
            try:
                if p['type'] == 'by3pts':
                    i1, i2, i3 = p['indices']
                    n, d = g.plane_from_3points(
                        self.points[i1], self.points[i2], self.points[i3])
                    p['n'], p['d'] = n.tolist(), d
                elif p['type'] == 'byptseg':
                    i = p['point']
                    a, b = self.segments[p['segment']]
                    n, d = g.plane_from_3points(
                        self.points[i], self.points[a], self.points[b])
                    p['n'], p['d'] = n.tolist(), d
                elif p['type'] == 'parallel':
                    pi, i = p['base'], p['point']
                    n = np.array(self.planes[pi]['n'])
                    p['n'] = n.tolist()
                    p['d'] = float(np.dot(n, np.array(self.points[i])))
            except (ValueError, IndexError):
                pass

    def delete_last(self):
        for lst in [self.sections, self.planes, self.polyhedra,
                    self.segments, self.points]:
            if lst:
                lst.pop()
                return True
        return False

    # сериализация
    def to_dict(self):
        return {
            'points': self.points,
            'segments': [list(s) for s in self.segments],
            'planes': self.planes,
            'polyhedra': self.polyhedra,
            'sections': self.sections,
        }

    @classmethod
    def from_dict(cls, data):
        s = cls()
        s.points = [list(p) for p in data.get('points', [])]
        s.segments = [tuple(seg) for seg in data.get('segments', [])]
        s.planes = list(data.get('planes', []))
        s.polyhedra = list(data.get('polyhedra', []))
        s.sections = list(data.get('sections', []))
        return s

    def save(self, path):
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(self.to_dict(), f)

    @classmethod
    def load(cls, path):
        with open(path, encoding='utf-8') as f:
            return cls.from_dict(json.load(f))

    # утилиты
    @staticmethod
    def _check_idx(idx, size, what):
        if not (0 <= idx < size):
            raise ValueError(
                f"Индекс {what} {idx} вне диапазона (0..{size - 1})")
