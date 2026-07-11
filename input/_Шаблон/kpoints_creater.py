#!/usr/bin/env python3
"""
Минималистичный генератор KPOINTS для VASP.
Gamma-центрированная сетка с возможностью смещения.
"""

from pathlib import Path


def read_way_file(script_dir='.'):
    """Читает строку 3 из way.txt (output_dir)."""
    way_file = Path(script_dir).parent / 'way.txt'

    with open(way_file, 'r') as f:
        lines = [line.strip() for line in f.readlines() if line.strip()]

    return {'output_dir': Path(lines[2])}


def write_kpoints(calc_name, grid=[4, 4, 4], shift=[0, 0, 0], comment='KPOINTS', output_dir=None, script_dir='.'):
    """
    Записывает KPOINTS файл с Gamma-центрированной сеткой.

    Args:
        calc_name: имя папки расчета
        grid: [nx, ny, nz] — число k-точек по осям
        shift: [sx, sy, sz] — смещение сетки (обычно 0 или 0.5)
        comment: строка комментария
        output_dir: базовая папка (если None — из way.txt)
        script_dir: путь к скрипту (для чтения way.txt)

    Returns:
        Path: путь к KPOINTS
    """
    # --- 1. Определяем output_dir ---
    if output_dir is None:
        output_dir = read_way_file(script_dir)['output_dir']
    else:
        output_dir = Path(output_dir)

    # --- 2. Создаем папку ---
    calc_path = output_dir / calc_name
    calc_path.mkdir(parents=True, exist_ok=True)
    kpoints_path = calc_path / 'KPOINTS'

    # --- 3. Записываем KPOINTS ---
    with open(kpoints_path, 'w') as f:
        f.write(f"{comment}\n")
        f.write("0\n")  # Автоматическая генерация
        f.write("Gamma\n")  # Gamma-центрированная
        f.write(f"{grid[0]} {grid[1]} {grid[2]}\n")
        f.write(f"{shift[0]} {shift[1]} {shift[2]}\n")  # Смещение

    print(f"✅ KPOINTS создан: {kpoints_path}")
    print(f"   Сетка: {grid[0]}x{grid[1]}x{grid[2]}")
    print(f"   Смещение: {shift[0]} {shift[1]} {shift[2]}")
    return kpoints_path