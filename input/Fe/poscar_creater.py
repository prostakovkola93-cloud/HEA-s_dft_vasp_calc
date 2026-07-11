#!/usr/bin/env python3
"""
Генератор POSCAR для HEA и стехиометрических структур.
Работает как модуль в среде Python.
"""

import os
import sys
import random
from pathlib import Path
from ase import Atoms
from ase.build import bulk, make_supercell
from ase.io import write
from ase.cell import Cell
import numpy as np


# ============================================================
# 1. Чтение way.txt (только для пути output)
# ============================================================
def read_way_file(script_dir='.'):
    """
    Читает way.txt. Нам нужна только строка 3 (output_dir).
    """
    way_file = Path(script_dir).parent / 'way.txt'


    with open(way_file, 'r') as f:
        lines = [line.strip() for line in f.readlines() if line.strip()]

    output_dir = Path(lines[2]) if len(lines) >= 3 else Path('./calculations')
    return {'output_dir': output_dir}


# ============================================================
# 2. Генерация стехиометрической структуры (L1₂) - ИСПРАВЛЕНА
# ============================================================
def generate_stoichiometric_l12(elements, cell_params, supercell_dims):
    """
    Генерирует структуру L1₂ (Fe3Al, Ni3Al, etc.)
    """
    a, b, c, alpha, beta, gamma = cell_params
    nx, ny, nz = supercell_dims

    # Кубическая ячейка (суперячейка)
    cell = Cell.fromcellpar([a * nx, a * ny, a * nz, 90, 90, 90])

    main_elem = elements[0]  # Fe
    sub_elem = elements[1]  # Al

    # Базис L1₂ в кубическом представлении
    basis = [
        (sub_elem, [0.0, 0.0, 0.0]),  # угол
        (main_elem, [0.5, 0.5, 0.0]),  # центр грани XY
        (main_elem, [0.5, 0.0, 0.5]),  # центр грани XZ
        (main_elem, [0.0, 0.5, 0.5]),  # центр грани YZ
    ]

    # Заполняем суперячейку
    symbols = []
    positions = []

    for ix in range(nx):
        for iy in range(ny):
            for iz in range(nz):
                shift = [ix / nx, iy / ny, iz / nz]
                for elem, pos in basis:
                    frac_pos = [
                        (pos[0] + shift[0]) / nx,
                        (pos[1] + shift[1]) / ny,
                        (pos[2] + shift[2]) / nz
                    ]
                    symbols.append(elem)
                    positions.append(frac_pos)

    atoms = Atoms(symbols=symbols, scaled_positions=positions, cell=cell, pbc=True)
    return atoms


# ============================================================
# 3. Генерация случайного HEA (ПОЛНОСТЬЮ ИСПРАВЛЕНА)
# ============================================================
def generate_random_alloy(elements, concentrations, cell_params, supercell_dims):
    """
    Генерирует случайный сплав (HEA) с правильными дробными координатами.
    Использует примитивный базис FCC для полного заполнения ячейки.
    """
    a = cell_params[0]
    nx, ny, nz = supercell_dims

    # Кубическая ячейка (суперячейка)
    cell = Cell.fromcellpar([a * nx, a * ny, a * nz, 90, 90, 90])

    # --- 1. Создаем ВСЕ узлы решетки в суперячейке ---
    # Используем примитивный базис FCC:
    # атомы в углах (0,0,0) и центрах граней (0.5,0.5,0), (0.5,0,0.5), (0,0.5,0.5)

    all_positions = []

    # Базисные позиции FCC в кубическом представлении
    basis_positions = [
        [0.0, 0.0, 0.0],  # угол
        [0.5, 0.5, 0.0],  # центр грани XY
        [0.5, 0.0, 0.5],  # центр грани XZ
        [0.0, 0.5, 0.5]  # центр грани YZ
    ]

    # Заполняем суперячейку
    for ix in range(nx):
        for iy in range(ny):
            for iz in range(nz):
                # Сдвиг для каждой элементарной ячейки
                for pos in basis_positions:
                    frac_pos = [
                        (pos[0] + ix) / nx,
                        (pos[1] + iy) / ny,
                        (pos[2] + iz) / nz
                    ]
                    all_positions.append(frac_pos)

    n_sites = len(all_positions)  # nx*ny*nz * 4

    # --- 2. Вероятностное заполнение узлов ---
    atom_list = []
    for i in range(n_sites):
        rand = random.random()
        cum_prob = 0
        chosen = elements[0]
        for elem, conc in zip(elements, concentrations):
            cum_prob += conc
            if rand < cum_prob:
                chosen = elem
                break
        atom_list.append(chosen)

    # --- 3. Проверка состава ---
    actual_counts = {}
    for elem in elements:
        actual_counts[elem] = atom_list.count(elem)

    expected_counts = {}
    for elem, conc in zip(elements, concentrations):
        expected_counts[elem] = conc * n_sites

    print(f"📌 Ожидаемый состав: {expected_counts}")
    print(f"📌 Фактический состав: {actual_counts}")

    # Проверяем отклонение (10%)
    max_deviation = 0.10
    is_valid = True
    for elem in elements:
        expected = expected_counts[elem]
        actual = actual_counts[elem]
        if expected > 0 and abs(actual - expected) / expected > max_deviation:
            is_valid = False
            print(f"⚠️  {elem}: ожидалось ~{expected:.1f}, получено {actual}")
            break

    # --- 4. Перегенерация если нужно ---
    max_attempts = 100
    attempt = 0
    while not is_valid and attempt < max_attempts:
        attempt += 1
        atom_list = []
        for i in range(n_sites):
            rand = random.random()
            cum_prob = 0
            chosen = elements[0]
            for elem, conc in zip(elements, concentrations):
                cum_prob += conc
                if rand < cum_prob:
                    chosen = elem
                    break
            atom_list.append(chosen)

        actual_counts = {}
        for elem in elements:
            actual_counts[elem] = atom_list.count(elem)

        is_valid = True
        for elem in elements:
            expected = expected_counts[elem]
            actual = actual_counts[elem]
            if expected > 0 and abs(actual - expected) / expected > max_deviation:
                is_valid = False
                break

    if is_valid:
        print(f"✅ Валидная структура (попытка {attempt + 1})")
        print(f"   Состав: {actual_counts}")
    else:
        print(f"⚠️  Использую последнюю структуру (попытка {attempt + 1})")

    # --- 5. Создаем Atoms ---
    atoms = Atoms(symbols=atom_list, scaled_positions=all_positions,
                  cell=cell, pbc=True)

    return atoms


# ============================================================
# 4. Функция записи POSCAR
# ============================================================
def write_poscar(atoms, poscar_path):
    """
    Записывает POSCAR с правильными дробными координатами.
    """
    symbols = atoms.get_chemical_symbols()
    cell = atoms.cell
    scaled_pos = atoms.get_scaled_positions()

    # Определяем уникальные элементы и их количество
    unique_elements = []
    counts = []
    for elem in symbols:
        if elem not in unique_elements:
            unique_elements.append(elem)
            counts.append(1)
        else:
            idx = unique_elements.index(elem)
            counts[idx] += 1

    # Формируем строки
    elem_line = "  ".join(unique_elements) + "\n"
    count_line = "   ".join(map(str, counts)) + "\n"

    # Формируем координаты (в дробных единицах)
    pos_lines = []
    for pos in scaled_pos:
        pos_lines.append(f"  {pos[0]:.16f}  {pos[1]:.16f}  {pos[2]:.16f}")

    # Собираем POSCAR
    content = [
        f"{atoms.get_chemical_formula()} supercell\n",
        " 1.0000000000000000\n",
    ]

    for vec in cell:
        content.append(f"     {vec[0]:.16f}  {vec[1]:.16f}  {vec[2]:.16f}\n")

    content.append(" " + elem_line)
    content.append(" " + count_line)
    content.append("Direct\n")
    for line in pos_lines:
        content.append(line + "\n")

    with open(poscar_path, 'w') as f:
        f.writelines(content)


# ============================================================
# 5. Основная функция
# ============================================================
def generate_poscar(
        stoiheom,
        elements,
        cell_params,
        supercell_dims,
        concentrations=None,
        output_dir=None,
        calc_name='hea_1',
        script_dir='.'
):
    """
    Генерирует POSCAR и сохраняет в файл.
    """
    if output_dir is None:
        paths = read_way_file(script_dir)
        output_dir = paths['output_dir']
    else:
        output_dir = Path(output_dir)

    calc_path = Path(output_dir) / calc_name
    calc_path.mkdir(parents=True, exist_ok=True)

    print(f"📁 Сохраняю в {calc_path}")

    if stoiheom:
        atoms = generate_stoichiometric_l12(
            elements, cell_params, supercell_dims
        )
        struct_type = "стехиометрическая L1₂"
        print(f"🔬 Генерирую L1₂: {elements[0]}_3{elements[1]}")
    else:
        if concentrations is None:
            concentrations = [1.0 / len(elements)] * len(elements)
        elif abs(sum(concentrations) - 1.0) > 1e-6:
            print("⚠️  Концентрации нормированы")
            concentrations = [c / sum(concentrations) for c in concentrations]

        atoms = generate_random_alloy(
            elements, concentrations, cell_params, supercell_dims
        )
        struct_type = "случайный HEA"
        print(f"🔬 Генерирую случайный сплав: {elements}")

    poscar_path = calc_path / 'POSCAR'
    write_poscar(atoms, poscar_path)

    print(f"✅ POSCAR создан: {poscar_path}")
    print(f"   Атомов: {len(atoms)}")

    return atoms, poscar_path


# ============================================================
# 6. Запуск из командной строки
# ============================================================
if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description='Генератор POSCAR')
    parser.add_argument('calc_name', help='Имя папки расчета')
    parser.add_argument('--stoiheom', action='store_true',
                        help='Стехиометрическая L1₂ структура')
    parser.add_argument('--elements', nargs='+', required=True,
                        help='Элементы: Fe Al или Fe Ni Cr')
    parser.add_argument('--cell', nargs=6, type=float,
                        default=[3.52, 3.52, 3.52, 90, 90, 90],
                        help='Параметры ячейки')
    parser.add_argument('--supercell', nargs=3, type=int, default=[2, 2, 2],
                        help='Размеры суперячейки')
    parser.add_argument('--concentrations', nargs='+', type=float, default=None,
                        help='Концентрации (только для случайного сплава)')

    args = parser.parse_args()

    atoms, path = generate_poscar(
        stoiheom=args.stoiheom,
        elements=args.elements,
        cell_params=args.cell,
        supercell_dims=args.supercell,
        concentrations=args.concentrations,
        calc_name=args.calc_name
    )