import os
import sys
import subprocess
from pathlib import Path


# ============================================================
# 1. Чтение way.txt
# ============================================================
def read_way_file(script_dir='.'):
    """
    Читает way.txt из корня проекта.
    Формат:
        строка 1: путь к базе POTCAR
        строка 2: команда запуска VASP
        строка 3: путь для OUTPUT
    """
    way_file = Path(script_dir).parent / 'way.txt'

    with open(way_file, 'r') as f:
        lines = [line.strip() for line in f.readlines() if line.strip()]

    return {'potcar_base': Path(lines[0])}


# ============================================================
# 2. Чтение POTCAR с поддержкой .Z
# ============================================================
def read_potcar_file(potcar_dir, element):
    """
    Читает POTCAR для элемента, распаковывая .Z через Python (работает на Windows).
    """
    base = Path(potcar_dir) / element

    # Проверяем распакованный файл
    potcar_unpacked = base / 'POTCAR'
    if potcar_unpacked.exists():
        with open(potcar_unpacked, 'r') as f:
            return f.read()

    # Проверяем сжатый .Z
    potcar_z = base / 'POTCAR.Z'
    if potcar_z.exists():
        print(f"   📦 Распаковываю {element}/POTCAR.Z через Python...")
        try:
            import zlib
            with open(potcar_z, 'rb') as f:
                compressed_data = f.read()
                # Для .Z: первые 2 байта — магическое число, остальное — сжатые данные
                decompressed = zlib.decompress(compressed_data[2:], -zlib.MAX_WBITS)
                return decompressed.decode('utf-8', errors='ignore')
        except Exception as e:
            print(f"   ❌ Ошибка распаковки {element}/POTCAR.Z: {e}")
            raise

    raise FileNotFoundError(f"Не найден POTCAR для {element} в {base}")


# ============================================================
# 3. Основная функция: создание POTCAR
# ============================================================
def create_potcar(elements, output_dir, calc_name, script_dir='.', verbose=True):
    """
    Собирает POTCAR из базы, автоматически распаковывая .Z архивы.

    Args:
        elements: список элементов в порядке POSCAR
        output_dir: папка с расчетами
        calc_name: имя папки расчета
        script_dir: путь к скрипту (для чтения way.txt)
        verbose: печатать информацию

    Returns:
        potcar_path: путь к созданному файлу POTCAR
    """

    # Определяем путь к базе POTCAR
    paths = read_way_file(script_dir)
    potcar_base = paths['potcar_base']

    # Путь для сохранения POTCAR
    calc_path = Path(output_dir) / calc_name
    calc_path.mkdir(parents=True, exist_ok=True)
    potcar_path = calc_path / 'POTCAR'

    if verbose:
        print(f"📁 Сохраняю: {potcar_path}")
        print(f"📂 База: {potcar_base}")
        print(f"🧪 Элементы: {elements}")

    # --- Собираем POTCAR ---
    with open(potcar_path, 'w') as out_f:
        for elem in elements:
            try:
                content = read_potcar_file(potcar_base, elem)
                out_f.write(content)
                if verbose:
                    print(f"   ✅ Добавлен {elem}")
            except FileNotFoundError as e:
                print(f"❌ Ошибка: {e}")
                return None
            except Exception as e:
                print(f"❌ Ошибка при чтении POTCAR для {elem}: {e}")
                return None

    if verbose:
        print(f"✅ POTCAR создан: {potcar_path}")
        print(f"   Размер: {potcar_path.stat().st_size} байт")

    return potcar_path


# ============================================================
# 4. Запуск из командной строки
# ============================================================
if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description='Создание POTCAR для VASP')
    parser.add_argument('calc_name', help='Имя папки расчета')
    parser.add_argument('--elements', nargs='+', required=True,
                        help='Элементы в порядке POSCAR (например, Fe Al)')
    parser.add_argument('--output', default='calculations',
                        help='Папка для расчетов (по умолчанию: calculations)')

    args = parser.parse_args()

    potcar_path = create_potcar(
        elements=args.elements,
        output_dir=args.output,
        calc_name=args.calc_name
    )