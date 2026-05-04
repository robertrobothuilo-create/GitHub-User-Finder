import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import json
import os
import urllib.request
import urllib.error
from datetime import datetime

FAVORITES_FILE = "favorites.json"
GITHUB_API_URL = "https://api.github.com/users/"


def load_favorites():
    if os.path.exists(FAVORITES_FILE):
        try:
            with open(FAVORITES_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError):
            return []
    return []


def save_favorites(favorites):
    with open(FAVORITES_FILE, "w", encoding="utf-8") as f:
        json.dump(favorites, f, ensure_ascii=False, indent=2)


def fetch_user(username: str) -> dict:
    """Fetch GitHub user data from API."""
    url = GITHUB_API_URL + username
    req = urllib.request.Request(url, headers={"User-Agent": "GitHub-User-Finder/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode())
            return {
                "login": data.get("login", ""),
                "name": data.get("name", ""),
                "company": data.get("company", ""),
                "location": data.get("location", ""),
                "public_repos": data.get("public_repos", 0),
                "followers": data.get("followers", 0),
                "following": data.get("following", 0),
                "created_at": data.get("created_at", ""),
                "html_url": data.get("html_url", ""),
                "avatar_url": data.get("avatar_url", ""),
            }
    except urllib.error.HTTPError as e:
        if e.code == 404:
            raise ValueError(f"Пользователь '{username}' не найден.")
        else:
            raise ValueError(f"Ошибка API GitHub: {e.code} {e.reason}")
    except urllib.error.URLError:
        raise ValueError("Нет соединения с интернетом.")
    except Exception as e:
        raise ValueError(f"Неизвестная ошибка: {e}")


class GitHubUserFinder:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("GitHub User Finder — Поиск пользователей GitHub")
        self.root.resizable(False, False)

        self.favorites = load_favorites()
        self.current_user = None

        self._build_search_frame()
        self._build_result_frame()
        self._build_favorites_frame()

        self.refresh_favorites_list()

    # ── Search UI ──────────────────────────────────────────────────────────

    def _build_search_frame(self):
        frame = ttk.LabelFrame(self.root, text="Поиск пользователя", padding=12)
        frame.grid(row=0, column=0, padx=10, pady=8, sticky="ew")

        ttk.Label(frame, text="Имя пользователя GitHub:").grid(row=0, column=0, sticky="w")
        self.search_var = tk.StringVar()
        ttk.Entry(frame, textvariable=self.search_var, width=30).grid(
            row=0, column=1, padx=6)

        ttk.Button(frame, text="Найти", command=self.search_user).grid(
            row=0, column=2, padx=6)
        ttk.Button(frame, text="Очистить", command=self.clear_search).grid(
            row=0, column=3, padx=6)

    # ── Result UI ──────────────────────────────────────────────────────────

    def _build_result_frame(self):
        frame = ttk.LabelFrame(self.root, text="Результат поиска", padding=12)
        frame.grid(row=1, column=0, padx=10, pady=4, sticky="ew")

        self.result_text = scrolledtext.ScrolledText(frame, width=70, height=12,
                                                     font=("Consolas", 10))
        self.result_text.grid(row=0, column=0, columnspan=2, pady=4)
        self.result_text.config(state="disabled")

        ttk.Button(frame, text="Добавить в избранное", command=self.add_to_favorites).grid(
            row=1, column=0, pady=4)
        ttk.Button(frame, text="Открыть профиль в браузере", command=self.open_profile).grid(
            row=1, column=1, pady=4)

    # ── Favorites UI ──────────────────────────────────────────────────────

    def _build_favorites_frame(self):
        frame = ttk.LabelFrame(self.root, text="Избранные пользователи", padding=10)
        frame.grid(row=2, column=0, padx=10, pady=4, sticky="nsew")

        cols = ("login", "name", "repos", "followers", "added")
        self.fav_tree = ttk.Treeview(frame, columns=cols, show="headings", height=8)

        headers = {
            "login": ("Логин", 120),
            "name": ("Имя", 150),
            "repos": ("Репозитории", 100),
            "followers": ("Подписчики", 100),
            "added": ("Добавлен", 120),
        }
        for col, (text, width) in headers.items():
            self.fav_tree.heading(col, text=text)
            self.fav_tree.column(col, width=width, anchor="center")

        sb = ttk.Scrollbar(frame, orient="vertical", command=self.fav_tree.yview)
        self.fav_tree.configure(yscrollcommand=sb.set)
        self.fav_tree.grid(row=0, column=0, sticky="nsew")
        sb.grid(row=0, column=1, sticky="ns")

        ttk.Button(self.root, text="Удалить из избранного",
                   command=self.remove_favorite).grid(row=3, column=0, pady=4)

    # ── Logic ──────────────────────────────────────────────────────────────

    def validate_search(self, username: str) -> str:
        username = username.strip()
        if not username:
            raise ValueError("Введите имя пользователя GitHub.")
        if len(username) > 39:
            raise ValueError("Имя пользователя слишком длинное.")
        return username

    def search_user(self):
        try:
            username = self.validate_search(self.search_var.get())
        except ValueError as e:
            messagebox.showerror("Ошибка", str(e))
            return

        try:
            self.current_user = fetch_user(username)
        except ValueError as e:
            messagebox.showerror("Ошибка", str(e))
            return

        # Format result text
        user = self.current_user
        lines = [
            f"Логин: {user['login']}",
            f"Имя: {user['name'] or 'Не указано'}",
            f"Компания: {user['company'] or 'Не указано'}",
            f"Местоположение: {user['location'] or 'Не указано'}",
            f"Публичные репозитории: {user['public_repos']}",
            f"Подписчики: {user['followers']}",
            f"Подписки: {user['following']}",
            f"Аккаунт создан: {user['created_at'][:10]}",
            f"Ссылка: {user['html_url']}",
        ]
        self.result_text.config(state="normal")
        self.result_text.delete(1.0, tk.END)
        self.result_text.insert(1.0, "\n".join(lines))
        self.result_text.config(state="disabled")

    def clear_search(self):
        self.search_var.set("")
        self.current_user = None
        self.result_text.config(state="normal")
        self.result_text.delete(1.0, tk.END)
        self.result_text.config(state="disabled")

    def add_to_favorites(self):
        if not self.current_user:
            messagebox.showinfo("Добавление", "Сначала найдите пользователя.")
            return

        login = self.current_user["login"]
        # Check if already in favorites
        for fav in self.favorites:
            if fav["login"] == login:
                messagebox.showinfo("Добавление", f"{login} уже в избранном.")
                return

        fav_entry = {
            "login": login,
            "name": self.current_user["name"],
            "public_repos": self.current_user["public_repos"],
            "followers": self.current_user["followers"],
            "added": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "html_url": self.current_user["html_url"],
        }
        self.favorites.append(fav_entry)
        save_favorites(self.favorites)
        self.refresh_favorites_list()
        messagebox.showinfo("Добавлено", f"{login} добавлен в избранное.")

    def remove_favorite(self):
        selected = self.fav_tree.selection()
        if not selected:
            messagebox.showinfo("Удаление", "Выберите пользователя из списка.")
            return

        login = self.fav_tree.item(selected[0], "values")[0]
        self.favorites = [f for f in self.favorites if f["login"] != login]
        save_favorites(self.favorites)
        self.refresh_favorites_list()
        messagebox.showinfo("Удалено", f"{login} удалён из избранного.")

    def refresh_favorites_list(self):
        for row in self.fav_tree.get_children():
            self.fav_tree.delete(row)
        for fav in self.favorites:
            self.fav_tree.insert("", "end", values=(
                fav["login"],
                fav["name"] or "",
                fav["public_repos"],
                fav["followers"],
                fav["added"],
            ))

    def open_profile(self):
        if not self.current_user:
            messagebox.showinfo("Профиль", "Сначала найдите пользователя.")
            return
        import webbrowser
        webbrowser.open(self.current_user["html_url"])


def main():
    root = tk.Tk()
    GitHubUserFinder(root)
    root.mainloop()


if __name__ == "__main__":
    main()
