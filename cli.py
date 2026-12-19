"""Консольный интерфейс: --help, пакетный режим, рендер в PNG."""
import argparse
import sys
import traceback

DEBUG = False


def _error(msg):
    print(f"Ошибка: {msg}", file=sys.stderr)


def _handle_exception(e):
    if DEBUG:
        traceback.print_exc()
    else:
        _error(str(e))


def execute_command(scene, cmd, args):
    """Выполнить одну команду скрипта. Возвращает scene."""
    if cmd == 'add_point':
        if len(args) < 3:
            raise ValueError("использование: add_point x y z")
        x, y, z = map(float, args[:3])
        scene.add_point(x, y, z)
    elif cmd == 'add_segment':
        i, j = map(int, args[:2])
        scene.add_segment(i, j)
    elif cmd == 'add_plane_3pts':
        i, j, k = map(int, args[:3])
        scene.add_plane_3pts(i, j, k)
    elif cmd == 'add_plane_pt_seg':
        i, s = map(int, args[:2])
        scene.add_plane_pt_seg(i, s)
    elif cmd == 'add_plane_parallel':
        p, i = map(int, args[:2])
        scene.add_plane_parallel(p, i)
    elif cmd == 'add_cube':
        size = float(args[0]) if args else 1.0
        scene.add_cube(size)
    elif cmd == 'add_tetrahedron':
        scene.add_tetrahedron(float(args[0]) if args else 1.0)
    elif cmd == 'add_pyramid':
        scene.add_pyramid(int(args[0]) if args else 4)
    elif cmd == 'add_section':
        p, h = map(int, args[:2])
        scene.add_section(p, h)
    elif cmd == 'move_point':
        i = int(args[0])
        x, y, z = map(float, args[1:4])
        scene.move_point(i, x, y, z)
    elif cmd == 'delete_last':
        scene.delete_last()
    elif cmd == 'save':
        scene.save(args[0])
    elif cmd == 'load':
        from scene import Scene
        scene = Scene.load(args[0])
    elif cmd == 'print':
        print(scene.to_dict())
    else:
        raise ValueError(f"неизвестная команда: {cmd}")
    return scene


def run_batch(script_path):
    from scene import Scene
    scene = Scene()
    with open(script_path, encoding='utf-8') as f:
        for lineno, raw in enumerate(f, 1):
            line = raw.strip()
            if not line or line.startswith('#'):
                continue
            parts = line.split()
            try:
                scene = execute_command(scene, parts[0], parts[1:])
            except Exception as e:
                if DEBUG:
                    traceback.print_exc()
                print(f"Ошибка в строке {lineno} ({line}): {e}", file=sys.stderr)
                return 1
    return 0


def render_to_file(scene_path, output_path, elev=30, azim=-60, roll=0):
    import matplotlib
    matplotlib.use('Agg')
    from matplotlib.figure import Figure
    from scene import Scene
    import renderer

    scene = Scene.load(scene_path)
    fig = Figure(figsize=(8, 8))
    ax = fig.add_subplot(111, projection='3d')
    renderer.render(scene, ax, elev, azim, roll)
    fig.savefig(output_path, dpi=100)
    print(f"Сохранено: {output_path}")


def main():
    global DEBUG
    parser = argparse.ArgumentParser(
        description="Простой 3D-редактор.",
        epilog=("Примеры:\n"
                "  python cli.py                             # GUI\n"
                "  python cli.py --batch demo_script.txt     # пакетный режим\n"
                "  python cli.py --render scene.json out.png # рендер в PNG\n"),
        formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--batch', metavar='FILE',
                        help='Выполнить скрипт пакетно')
    parser.add_argument('--render', nargs=2, metavar=('SCENE', 'OUTPUT'),
                        help='Отрисовать сцену в PNG')
    parser.add_argument('--view', nargs=3, type=float, default=[30, -60, 0],
                        metavar=('ELEV', 'AZIM', 'ROLL'),
                        help='Углы обзора для --render (по умолчанию 30 -60 0)')
    parser.add_argument('--debug', action='store_true',
                        help='Показывать traceback при ошибках')
    args = parser.parse_args()

    if args.debug:
        DEBUG = True

    try:
        if args.batch:
            return run_batch(args.batch)
        if args.render:
            elev, azim, roll = args.view
            render_to_file(args.render[0], args.render[1], elev, azim, roll)
            return 0
        from main import launch_gui
        launch_gui()
        return 0
    except FileNotFoundError as e:
        _error(f"файл не найден: {e.filename}")
        return 1
    except Exception as e:
        _handle_exception(e)
        return 1


if __name__ == '__main__':
    sys.exit(main())
