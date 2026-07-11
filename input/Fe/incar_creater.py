#!/usr/bin/env python3
"""
Генератор INCAR для VASP с группировкой тегов по категориям.
"""

from pathlib import Path
from datetime import datetime


def read_way_file(script_dir='.'):
    """Читает строку 3 из way.txt (output_dir)."""
    way_file = Path(script_dir).parent / 'way.txt'
    with open(way_file, 'r') as f:
        lines = [line.strip() for line in f.readlines() if line.strip()]
    return {'output_dir': Path(lines[2]) if len(lines) >= 3 else Path('./calculations')}


# --- Группировка тегов по категориям ---
TAG_GROUPS = {
    'Общие': ['SYSTEM', 'ISTART', 'ICHARG'],
    'Точность': ['ENCUT', 'PREC', 'ADDGRID'],
    'Электронная сходимость (SCF)': ['ALGO', 'EDIFF', 'NELM', 'ISMEAR', 'SIGMA'],
    'Ионная релаксация': ['IBRION', 'ISIF', 'NSW', 'EDIFFG', 'POTIM'],
    'Магнетизм': ['ISPIN', 'MAGMOM', 'NUPDOWN', 'LORBIT'],
    'Анализ и вывод': ['LWAVE', 'LCHARG'],
    'Параллелизация': ['NCORE'],
}


def write_incar(calc_name, script_dir='.', **tags):
    """
    Записывает INCAR с группировкой по категориям.

    Args:
        calc_name: имя папки расчета
        script_dir: путь к скрипту (для чтения way.txt)
        **tags: любые теги VASP

    Returns:
        Path: путь к INCAR
    """
    output_dir = read_way_file(script_dir)['output_dir']
    calc_path = output_dir / calc_name
    calc_path.mkdir(parents=True, exist_ok=True)
    incar_path = calc_path / 'INCAR'

    with open(incar_path, 'w') as f:
        f.write(f"! INCAR для {calc_name}\n")
        f.write(f"! Создан: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write("!" + "=" * 60 + "\n\n")

        # Проходим по группам
        for group_name, tag_list in TAG_GROUPS.items():
            f.write(f"! ========== {group_name} ==========\n")
            for tag in tag_list:
                if tag in tags:
                    value = tags[tag]
                    if isinstance(value, float):
                        value_str = f"{value:.6f}".rstrip('0').rstrip('.')
                    else:
                        value_str = str(value)
                    f.write(f"{tag} = {value_str}\n")
            f.write("\n")

        # Обрабатываем теги, не попавшие ни в одну группу
        all_grouped = set().union(*TAG_GROUPS.values())
        remaining = set(tags.keys()) - all_grouped
        if remaining:
            f.write("! ========== Дополнительные теги ==========\n")
            for tag in sorted(remaining):
                value = tags[tag]
                if isinstance(value, float):
                    value_str = f"{value:.6f}".rstrip('0').rstrip('.')
                else:
                    value_str = str(value)
                f.write(f"{tag} = {value_str}\n")

    print(f"✅ INCAR создан: {incar_path}")
    return incar_path