
# BOMBERMAN
# Лабораторна робота
# Солонський Б.С ПЗПIз-24-1
# Наразі я перебуваю в Німеччині. На жаль, під час проведення заліку я не зможу бути присутнім, 
# оскільки в цей час буду в дорозі до офісу, де зараз проходжу практику. Сподіваюся на розуміння.



import os
import sys
import time
import pickle
import random
from typing import List, Tuple, Dict, Set

WALL = "#"           # Непробивна стіна
BRICK = "*"          # Цегла, яку можна підірвати
EMPTY = "."          # Порожня клітинка
EXIT = "E"           # Вихід (фініш)
PLAYER_CHAR = "P"    # Гравець
BOMB_CHAR = "B"      # Бомба
EXPLOSION_CHAR = "X" # Вибух
ENEMY_CHAR = "M"     # Ворог (монстр)

MAP_FILE = "level.txt"         # Файл для збереження карти
HIGHSCORE_FILE = "highscore.pkl" # Файл для таблиці рекордів 


CELL_RENDER_MAP = {
    WALL: "🟫",
    BRICK: "🧱",
    EMPTY: "  ",
    EXIT: "🏁",
    PLAYER_CHAR: "🙂",
    BOMB_CHAR: "💣",
    EXPLOSION_CHAR: "💥",
    ENEMY_CHAR: "👹"
}

# Команда для очищення консолі 
CLEAR_SCREEN = "\033[2J\033[H"


class GameOver(Exception):
    """Спеціальний клас помилки для завершення ігрового циклу."""
    def __init__(self, message: str, win: bool = False):
        super().__init__(message)
        self.win = win


# БАЗОВІ КЛАСИ (Об'єкти гри)

class GameObject:
    """Базовий клас для всіх об'єктів на полі (має координати x, y)."""
    def __init__(self, x: int, y: int):
        self.x = x
        self.y = y

    @property
    def pos(self):
        """Повертає позицію як кортеж (tuple) для зручного порівняння."""
        return self.x, self.y

class Player(GameObject):
    """Клас гравця: вміє рухатися та накопичувати бали."""
    def __init__(self, x: int, y: int):
        super().__init__(x, y)
        self.score = 0

    def move(self, dx: int, dy: int):
        self.x += dx
        self.y += dy

class Bomb(GameObject):
    """Клас бомби: має таймер до вибуху."""
    def __init__(self, x: int, y: int):
        super().__init__(x, y)
        self.timer = 2  # Кількість ходів до вибуху

    def tick(self):
        self.timer -= 1

class Explosion(GameObject):
    """Клас ефекту вибуху: зникає через 1 хід."""
    def __init__(self, x: int, y: int):
        super().__init__(x, y)
        self.timer = 1

    def tick(self):
        self.timer -= 1

class Enemy(GameObject):
    """Клас ворога: рухається випадковим чином."""
    def move_random(self, field):
        # Обираємо випадковий напрямок зі списку
        dx, dy = random.choice([(1,0), (-1,0), (0,1), (0,-1)])
        nx, ny = self.x + dx, self.y + dy
        # Перевірка: чи можна туди стати (тільки на порожнє місце)
        if field[ny][nx] == EMPTY:
            self.x = nx
            self.y = ny

# ЛІДЕРБОРД 

def load_scores():
    """Завантажує список рекордів за допомогою модуля pickle."""
    if not os.path.exists(HIGHSCORE_FILE):
        return []
    with open(HIGHSCORE_FILE, "rb") as f:
        return pickle.load(f)

def save_scores(scores):
    """Зберігає список рекордів у файл."""
    with open(HIGHSCORE_FILE, "wb") as f:
        pickle.dump(scores, f)

# ОСНОВНИЙ КЛАС ГРИ

class BombermanGame:
    def __init__(self):
        """Ініціалізація гри: завантаження карти, створення гравця та ворогів."""
        self.field = self._load_map()
        self.height = len(self.field)
        self.width = len(self.field[0])

        self.player = None
        self.enemies = []

        # Скануємо карту, щоб знайти початкові позиції гравця та ворогів
        for y in range(self.height):
            for x in range(self.width):
                if self.field[y][x] == PLAYER_CHAR:
                    self.player = Player(x, y)
                    self.field[y][x] = EMPTY # Видаляємо символ з карти, бо об'єкт вже створено
                elif self.field[y][x] == ENEMY_CHAR:
                    self.enemies.append(Enemy(x, y))
                    self.field[y][x] = EMPTY

        self._generate_bricks() # Додаємо випадкові руйнівні стіни

        self.bombs = []      # Список активних бомб
        self.explosions = [] # Список активних вибухів

    # КАРТА

    def _load_map(self):
        """Читає карту з файлу. Якщо файлу немає — створює дефолтну."""
        if not os.path.exists(MAP_FILE):
            demo_map = [
                "###########",
                "#P........#",
                "#.#.#.#.#.#",
                "#.....M...#",
                "#.#.#.#.#.#",
                "#.........#",
                "#.#.#.#.#.#",
                "#........E#",
                "###########",
            ]
            with open(MAP_FILE, "w") as f:
                f.write("\n".join(demo_map))

        with open(MAP_FILE) as f:
            return [list(line.strip()) for line in f]

    def _generate_bricks(self):
        """Рандомно розставляє цеглу на порожніх місцях з шансом 25%."""
        for y in range(1, self.height - 1):
            for x in range(1, self.width - 1):
                if self.field[y][x] == EMPTY and (x, y) != self.player.pos:
                    if random.random() < 0.25:
                        self.field[y][x] = BRICK

    # ВІДОБРАЖЕННЯ (Rendering)

    def render(self):
        """Малює поточний стан гри в консолі."""
        sys.stdout.write(CLEAR_SCREEN) 
        print(f"Score: {self.player.score}")

        for y in range(self.height):
            for x in range(self.width):
                pos = (x, y)
                # Пріоритет відображення: Гравець > Ворог > Бомба > Вибух > Стіна
                if pos == self.player.pos:
                    print(CELL_RENDER_MAP[PLAYER_CHAR], end="")
                elif any(e.pos == pos for e in self.enemies):
                    print(CELL_RENDER_MAP[ENEMY_CHAR], end="")
                elif any(b.pos == pos for b in self.bombs):
                    print(CELL_RENDER_MAP[BOMB_CHAR], end="")
                elif any(ex.pos == pos for ex in self.explosions):
                    print(CELL_RENDER_MAP[EXPLOSION_CHAR], end="")
                else:
                    print(CELL_RENDER_MAP[self.field[y][x]], end="")
            print() 

    # ЛОГІКА

    def move_player(self, dx, dy):
        """Перевіряє можливість ходу гравця та обробляє перемогу."""
        nx, ny = self.player.x + dx, self.player.y + dy
        # Не можна ходити крізь стіни або цеглу
        if self.field[ny][nx] in (WALL, BRICK):
            return
        # Якщо наступили на вихід — кінець гри
        if self.field[ny][nx] == EXIT:
            raise GameOver("Ви виграли!", True)
        self.player.move(dx, dy)

    def place_bomb(self):
        """Створює бомбу на місці гравця, якщо її там ще немає."""
        if not any(b.pos == self.player.pos for b in self.bombs):
            self.bombs.append(Bomb(*self.player.pos))

    def explosion_cells(self, x, y):
        """Розраховує клітинки, які охоплює вибух (центр + 4 сторони)."""
        cells = {(x, y)}
        for dx, dy in [(1,0), (-1,0), (0,1), (0,-1)]:
            cells.add((x + dx, y + dy))
        return cells

    def update(self):
        """Головна логіка оновлення стану гри (бомби, вороги, зіткнення)."""
        # 1. Обробка бомб
        for bomb in self.bombs[:]:
            bomb.tick()
            if bomb.timer <= 0:
                self.bombs.remove(bomb)
                # Коли бомба вибухає, створюємо об'єкти вибуху
                for x, y in self.explosion_cells(*bomb.pos):
                    self.explosions.append(Explosion(x, y))

                    # Руйнування цегли
                    if self.field[y][x] == BRICK:
                        self.field[y][x] = EMPTY
                        self.player.score += 10

                    # Знищення ворогів
                    for enemy in self.enemies[:]:
                        if enemy.pos == (x, y):
                            self.enemies.remove(enemy)
                            self.player.score += 50

                    # Перевірка: чи не підірвався гравець
                    if (x, y) == self.player.pos:
                        raise GameOver("Ви загинули")

        # 2. Рух ворогів та перевірка зіткнення з гравцем
        for enemy in self.enemies:
            enemy.move_random(self.field)
            if enemy.pos == self.player.pos:
                raise GameOver("Вас зловив ворог")

        # 3. Очищення старих вибухів
        for ex in self.explosions[:]:
            ex.tick()
            if ex.timer <= 0:
                self.explosions.remove(ex)

    # ГОЛОВНИЙ ЦИКЛ (Main Loop)

    def run(self):
        """Запуск гри, обробка клавіатури та збереження рекорду."""
        try:
            while True:
                self.render()
                key = input("WASD — рух | B — бомба | Q — вихід: ").lower()

                if key == "q":
                    break
                elif key == "w":
                    self.move_player(0, -1)
                elif key == "s":
                    self.move_player(0, 1)
                elif key == "a":
                    self.move_player(-1, 0)
                elif key == "d":
                    self.move_player(1, 0)
                elif key == "b":
                    self.place_bomb()

                self.update() 
                time.sleep(0.15)

        except GameOver as g:
            # Обробка кінця гри (виграш або програш)
            self.render()
            print(g)

            # Робота з лідербордом
            name = input("Імʼя для рекорду: ") or "Гравець"
            scores = load_scores()
            scores.append((name, self.player.score))
            # Сортуємо за балами (від більшого до меншого)
            scores.sort(key=lambda x: x[1], reverse=True)
            save_scores(scores)

            print("\n🏆 ТОП-5 ГРАВЦІВ:")
            for i, (n, s) in enumerate(scores[:5], 1):
                print(f"{i}. {n} — {s}")


def main():
    """Створює екземпляр класу гри та запускає його."""
    BombermanGame().run()

if __name__ == "__main__":
    main()
