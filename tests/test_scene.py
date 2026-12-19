import unittest
import tempfile
import os
import numpy as np
from scene import Scene


class TestPointsAndSegments(unittest.TestCase):
    def test_add_point(self):
        s = Scene()
        self.assertEqual(s.add_point(0, 0, 0), 0)
        self.assertEqual(s.points, [[0, 0, 0]])

    def test_add_segment(self):
        s = Scene()
        s.add_point(0, 0, 0)
        s.add_point(1, 0, 0)
        s.add_segment(0, 1)
        self.assertEqual(s.segments, [(0, 1)])

    def test_segment_bad_idx(self):
        s = Scene()
        s.add_point(0, 0, 0)
        with self.assertRaises(ValueError):
            s.add_segment(0, 5)

    def test_segment_self(self):
        s = Scene()
        s.add_point(0, 0, 0)
        with self.assertRaises(ValueError):
            s.add_segment(0, 0)


class TestPlanes(unittest.TestCase):
    def test_3pts(self):
        s = Scene()
        for p in ([0, 0, 0], [1, 0, 0], [0, 1, 0]):
            s.add_point(*p)
        self.assertEqual(s.add_plane_3pts(0, 1, 2), 0)
        self.assertEqual(s.planes[0]['type'], 'by3pts')

    def test_3pts_collinear(self):
        s = Scene()
        for p in ([0, 0, 0], [1, 1, 1], [2, 2, 2]):
            s.add_point(*p)
        with self.assertRaises(ValueError):
            s.add_plane_3pts(0, 1, 2)

    def test_pt_seg(self):
        s = Scene()
        for p in ([0, 0, 0], [1, 0, 0], [0, 1, 0]):
            s.add_point(*p)
        s.add_segment(0, 1)
        s.add_plane_pt_seg(2, 0)
        self.assertEqual(s.planes[0]['type'], 'byptseg')

    def test_parallel(self):
        s = Scene()
        for p in ([0, 0, 0], [1, 0, 0], [0, 1, 0], [0, 0, 5]):
            s.add_point(*p)
        p1 = s.add_plane_3pts(0, 1, 2)
        p2 = s.add_plane_parallel(p1, 3)
        self.assertTrue(np.allclose(s.planes[p1]['n'], s.planes[p2]['n']))
        self.assertAlmostEqual(s.planes[p2]['d'], 5.0, places=9)

    def test_parallel_bad(self):
        s = Scene()
        s.add_point(0, 0, 0)
        with self.assertRaises(ValueError):
            s.add_plane_parallel(0, 0)


class TestCubeAndSection(unittest.TestCase):
    def test_cube(self):
        s = Scene()
        s.add_cube()
        self.assertEqual(len(s.points), 8)
        self.assertEqual(len(s.polyhedra), 1)

    def test_section(self):
        s = Scene()
        s.add_cube()
        s.add_point(0, 0, 0); s.add_point(1, 0, 0); s.add_point(0, 1, 0)
        p = s.add_plane_3pts(8, 9, 10)
        s.add_section(p, 0)
        self.assertGreaterEqual(len(s.sections[0]), 3)

    def test_section_no_intersect(self):
        s = Scene()
        s.add_cube()
        s.add_point(0, 0, 100); s.add_point(1, 0, 100); s.add_point(0, 1, 100)
        p = s.add_plane_3pts(8, 9, 10)
        with self.assertRaises(ValueError):
            s.add_section(p, 0)

    def test_section_bad_idx(self):
        s = Scene()
        with self.assertRaises(ValueError):
            s.add_section(0, 0)


class TestMoveAndDelete(unittest.TestCase):
    def test_move_point_updates_plane(self):
        s = Scene()
        for p in ([0, 0, 0], [1, 0, 0], [0, 1, 0]):
            s.add_point(*p)
        s.add_plane_3pts(0, 1, 2)
        s.move_point(2, 0, 2, 0)
        self.assertEqual(s.points[2], [0, 2, 0])
        # нормаль плоскости осталась коллинеарна z, но проверяем что пересчиталось
        self.assertAlmostEqual(abs(s.planes[0]['n'][2]), 1.0, places=9)

    def test_delete_last(self):
        s = Scene()
        s.add_point(0, 0, 0)
        s.add_point(1, 0, 0)
        self.assertTrue(s.delete_last())
        self.assertEqual(len(s.points), 1)
        self.assertTrue(s.delete_last())
        self.assertFalse(s.delete_last())


class TestSaveLoad(unittest.TestCase):
    def test_roundtrip(self):
        s = Scene()
        for p in ([0, 0, 0], [1, 0, 0], [0, 1, 0]):
            s.add_point(*p)
        s.add_segment(0, 1)
        s.add_plane_3pts(0, 1, 2)
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, 'scene.json')
            s.save(path)
            s2 = Scene.load(path)
            self.assertEqual(s2.points, s.points)
            self.assertEqual(s2.segments, s.segments)
            self.assertEqual(len(s2.planes), 1)
            self.assertEqual(s2.planes[0]['type'], 'by3pts')


if __name__ == '__main__':
    unittest.main()
