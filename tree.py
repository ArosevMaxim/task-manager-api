import os

# === ПОЛНОСТЬЮ СКРЫТЬ (даже имя не показывать) ===
HIDE_DIRS = {
    '__pycache__',
    '.git',
    '.idea',
    '.mypy_cache',
    '.pytest_cache',

}

# === ПОКАЗАТЬ КАК "folder/" + "└── ..." (без содержимого) ===
COLLAPSE_DIRS = {
    '.venv',
    'venv',
    'logs',
    'node_modules',
    'public',
    'postgres_data_dev',
    # ← добавьте сюда имя папки с Telegram-сессиями, например:
    'sources',
    # 'tg_data',
}

def print_tree(root_path: str, prefix: str = ''):
    try:
        items = sorted(os.listdir(root_path))
    except (PermissionError, FileNotFoundError):
        print(f"{prefix}└── [INACCESSIBLE]")
        return

    # Фильтруем: убираем скрытые системные папки
    visible_items = []
    for item in items:
        path = os.path.join(root_path, item)
        if os.path.isdir(path) and item in HIDE_DIRS:
            continue  # полностью пропускаем
        visible_items.append((item, os.path.isdir(path)))

    # Сортируем: сначала папки, потом файлы
    dirs = [name for name, is_dir in visible_items if is_dir]
    files = [name for name, is_dir in visible_items if not is_dir]
    all_items = dirs + files
    total = len(all_items)

    for i, item in enumerate(all_items):
        is_last = (i == total - 1)
        connector = "└── " if is_last else "├── "
        path = os.path.join(root_path, item)

        if item in dirs:
            display_name = item + '/'
            print(prefix + connector + display_name)
            if item in COLLAPSE_DIRS:
                inner_prefix = prefix + ("    " if is_last else "│   ")
                print(inner_prefix + "└── ...")
            else:
                inner_prefix = prefix + ("    " if is_last else "│   ")
                print_tree(path, inner_prefix)
        else:
            # Все файлы — без фильтрации
            print(prefix + connector + item)

if __name__ == "__main__":
    print(".")
    print_tree(".")