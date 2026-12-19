import unittest
import numpy as np
import geometry as g


class TestNormalize(unittest.TestCase):
    def test_normal(self):
        r = g.normalize([3.0, 4.0, 0.0])
        self.assertAlmostEqual(np.linalg.norm(r), 1.0, places=9)
        self.assertAlmostEqual(r[0], 0.6, places=9)

    def test_zero(self):
        r = g.normalize([0.0, 0.0, 0.0])
        self.assertTrue(np.all(r == 0))


class TestPlanes(unittest.TestCase):
    def test_3pts(self):
        n, d = g.plane_from_3points([0, 0, 0], [1, 0, 0], [0, 1, 0])
        self.assertAlmostEqual(abs(n[2]), 1.0, places=9)
        self.assertAlmostEqual(d, 0.0, places=9)

    def test_collinear(self):
        with self.assertRaises(ValueError):
            g.plane_from_3points([0, 0, 0], [1, 1, 1], [2, 2, 2])

    def test_point_segment(self):
        n, d = g.plane_from_point_segment([0, 0, 1], [0, 0, 0], [1, 0, 0])
        self.assertAlmostEqual(abs(n[1]), 1.0, places=9)

    def test_parallel(self):
        n, d = g.plane_parallel((np.array([0, 0, 1.0]), 0.0), [0, 0, 5])
        self.assertAlmostEqual(d, 5.0, places=9)

    def test_plane_basis(self):
        for n in [[0, 0, 1], [1, 0, 0], [0, 1, 0], [1, 1, 1], [0, 1, 1]]:
            u, v = g.plane_basis(n)
            nn = g.normalize(n)
            self.assertAlmostEqual(np.dot(u, nn), 0, places=9)
            self.assertAlmostEqual(np.dot(v, nn), 0, places=9)
            self.assertAlmostEqual(np.dot(u, v), 0, places=9)
            self.assertAlmostEqual(np.linalg.norm(u), 1.0, places=9)
            self.assertAlmostEqual(np.linalg.norm(v), 1.0, places=9)

    def test_plane_quad(self):
        quad = g.plane_quad((np.array([0, 0, 1.0]), 0.0), [1, 0, 0], size=1.0)
        self.assertEqual(quad.shape, (4, 3))
        for p in quad:
            self.assertAlmostEqual(p[2], 0.0, places=9)


class TestSection(unittest.TestCase):
    def _cube(self):
        verts = np.array([
            [-1, -1, -1], [1, -1, -1], [1, 1, -1], [-1, 1, -1],
            [-1, -1,  1], [1, -1,  1], [1, 1,  1], [-1, 1,  1],
        ])
        faces = [[0, 1, 2, 3], [4, 5, 6, 7], [0, 1, 5, 4],
                 [2, 3, 7, 6], [0, 3, 7, 4], [1, 2, 6, 5]]
        return verts, faces

    def test_cube_horizontal(self):
        verts, faces = self._cube()
        poly = g.section_plane_polyhedron(
            (np.array([0.0, 0.0, 1.0]), 0.0), verts, faces)
        self.assertIsNotNone(poly)
        self.assertEqual(len(poly), 4)
        for p in poly:
            self.assertAlmostEqual(p[2], 0.0, places=9)

    def test_no_intersect(self):
        verts, faces = self._cube()
        poly = g.section_plane_polyhedron(
            (np.array([0.0, 0.0, 1.0]), 100.0), verts, faces)
        self.assertIsNone(poly)


class TestRotation(unittest.TestCase):
    def test_identity(self):
        self.assertTrue(np.allclose(g.rotation_matrix(0, 0, 0), np.eye(3)))

    def test_90z(self):
        R = g.rotation_matrix(0, 0, 90)
        v = R @ np.array([1.0, 0, 0])
        self.assertTrue(np.allclose(v, [0, 1, 0], atol=1e-9))


if __name__ == '__main__':
    unittest.main()
