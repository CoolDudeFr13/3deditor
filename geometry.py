import numpy as np


def normalize(v):
    v = np.asarray(v, dtype=float)
    n = np.linalg.norm(v)
    return v / n if n > 1e-12 else v


def plane_from_3points(p1, p2, p3):
    p1, p2, p3 = np.asarray(p1), np.asarray(p2), np.asarray(p3)
    n = np.cross(p2 - p1, p3 - p1)
    if np.linalg.norm(n) < 1e-9:
        raise ValueError("Точки коллинеарны")
    n = n / np.linalg.norm(n)
    return n, float(np.dot(n, p1))


def plane_from_point_segment(p, a, b):
    return plane_from_3points(p, a, b)


def plane_parallel(plane, point):
    n, _ = plane
    return n, float(np.dot(n, np.asarray(point)))


def plane_basis(n):
    n = normalize(n)
    if abs(n[2]) < 0.9:
        u = np.cross(n, [0, 0, 1.0])
    else:
        u = np.cross(n, [1.0, 0, 0])
    u = normalize(u)
    v = np.cross(n, u)
    return u, v


def plane_quad(plane, center, size=3.0):
    n, d = plane
    u, v = plane_basis(n)
    c = np.asarray(center) - (np.dot(n, center) - d) * n
    return np.array([
        c + size * u + size * v,
        c - size * u + size * v,
        c - size * u - size * v,
        c + size * u - size * v,
    ])


def section_plane_polyhedron(plane, vertices, faces):
    n, d = plane
    edges = set()
    for f in faces:
        for i in range(len(f)):
            a, b = f[i], f[(i + 1) % len(f)]
            edges.add((min(a, b), max(a, b)))

    pts = []
    for a, b in edges:
        p1, p2 = vertices[a], vertices[b]
        v1 = np.dot(n, p1) - d
        v2 = np.dot(n, p2) - d
        if abs(v1) < 1e-9:
            pts.append(p1)
        if abs(v2) < 1e-9:
            pts.append(p2)
        if v1 * v2 < -1e-18:
            t = v1 / (v1 - v2)
            pts.append(p1 + t * (p2 - p1))

    if not pts:
        return None

    uniq = []
    for p in pts:
        if not any(np.linalg.norm(p - q) < 1e-6 for q in uniq):
            uniq.append(p)
    if len(uniq) < 3:
        return None

    pts = np.array(uniq)
    c = pts.mean(axis=0)
    u, v = plane_basis(n)
    angles = [np.arctan2(np.dot(p - c, v), np.dot(p - c, u)) for p in pts]
    return pts[np.argsort(angles)]
