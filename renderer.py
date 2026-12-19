"""Отрисовка сцены в matplotlib.

Вращение сцены выполняется через view_init(elev, azim, roll) — это
поворачивает и данные, и координатную сетку/оси. Матрица R не используется.
"""
import numpy as np
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import geometry as g


def render(scene, ax, elev=30, azim=-60, roll=0):
    ax.clear()

    # Поворот всего вида (сетка + оси + данные)
    # roll появился в matplotlib 3.6 — если версия старая, применяем без него
    try:
        ax.view_init(elev=elev, azim=azim, roll=roll)
    except TypeError:
        ax.view_init(elev=elev, azim=azim)

    ax.set_box_aspect([1, 1, 1])

    n_pts = len(scene.points)

    # Многогранники: непрозрачные белые грани → скрывают задние рёбра
    for ph in scene.polyhedra:
        if not all(i < n_pts for i in ph['vertex_indices']):
            continue
        verts = np.array([scene.points[i] for i in ph['vertex_indices']])
        faces = [[verts[i] for i in f] for f in ph['faces']]
        ax.add_collection3d(Poly3DCollection(
            faces, facecolors='white', edgecolors='black',
            alpha=1.0, linewidths=1.2))

    # Сечения
    for sec in scene.sections:
        pts = np.array(sec)
        ax.add_collection3d(Poly3DCollection(
            [pts], facecolors='gold', edgecolors='orange',
            alpha=0.85, linewidths=2.0))

    # Плоскости (полупрозрачные)
    for p in scene.planes:
        try:
            n = np.array(p['n'])
            d = p['d']
            if p['type'] == 'by3pts':
                center = np.mean([scene.points[i] for i in p['indices']], axis=0)
            else:
                center = np.array(scene.points[p['point']])
            quad = g.plane_quad((n, d), center, size=3.0)
            ax.add_collection3d(Poly3DCollection(
                [quad], facecolors='lightblue', edgecolors='blue',
                alpha=0.35, linewidths=1.2))
        except (KeyError, IndexError, ValueError):
            continue

    # Отрезки
    for i, j in scene.segments:
        if i >= n_pts or j >= n_pts:
            continue
        p1, p2 = scene.points[i], scene.points[j]
        ax.plot([p1[0], p2[0]], [p1[1], p2[1]], [p1[2], p2[2]],
                'r-', linewidth=2.5)

    # Точки
    for pt in scene.points:
        ax.scatter(*pt, color='red', s=50, depthshade=False)

    # Масштаб
    if scene.points:
        arr = np.array(scene.points)
        mn, mx = arr.min(axis=0), arr.max(axis=0)
        c = (mn + mx) / 2
        span = max((mx - mn).max() / 2, 1.0) * 1.8
        ax.set_xlim(c[0] - span, c[0] + span)
        ax.set_ylim(c[1] - span, c[1] + span)
        ax.set_zlim(c[2] - span, c[2] + span)
    else:
        ax.set_xlim(-5, 5); ax.set_ylim(-5, 5); ax.set_zlim(-5, 5)
