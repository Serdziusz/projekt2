import pygame
from collections import deque

# Stałe aplikacji
WINDOW_WIDTH = 800
WINDOW_HEIGHT = 600
BG_COLOR = (30, 30, 30)
DEFAULT_PLAYER_COLOR = (200, 200, 200)
PLAYER_RADIUS = 15
PLAYER_SPEED = 5  # piksele na tick
PATH_COLOR = (80, 160, 240)
PATH_WIDTH = 2

class PathManager:
    """
    Zarządza trasą obiektu:
    - zapis kolejnych pozycji na stosie (LIFO)
    - bufor wszystkich punktów ścieżki do rysowania (kolejność odwiedzin)
    - odtwarzanie trasy (cofanie lub animacja po stosie)
    """
    def __init__(self, max_points=10000):
        self.stack = []             # stos pozycji (x, y)
        self.path_points = deque()  # pełna ścieżka do rysowania, FIFO
        self.max_points = max_points
        self.playback_active = False

    def push(self, pos):
        if pos is None:
            return
        self.stack.append(pos)
        self.path_points.append(pos)
        if len(self.path_points) > self.max_points:
            # Ucinamy najstarsze, by nie zjadać pamięci
            self.path_points.popleft()

    def clear(self):
        self.stack.clear()
        self.path_points.clear()

    def start_playback(self):
        # Odtwarzanie: cofamy pozycje po stosie
        self.playback_active = True

    def stop_playback(self):
        self.playback_active = False

    def step_playback(self):
        """
        Zwraca następną pozycję do odtworzenia ze stosu (cofanie).
        Jeśli stos pusty, kończy odtwarzanie.
        """
        if not self.playback_active:
            return None
        if not self.stack:
            self.stop_playback()
            return None
        return self.stack.pop()

    def draw_path(self, surface):
        # Rysujemy linie łączące kolejne punkty na ścieżce
        if len(self.path_points) >= 2:
            pygame.draw.lines(surface, PATH_COLOR, False, list(self.path_points), PATH_WIDTH)


class Player:
    """
    Obiekt poruszany po ekranie:
    - sterowanie strzałkami (z zachowaniem granic okna)
    - kliknięcie myszą przenosi obiekt na wskazane współrzędne
    - zmiana koloru klawiszami R/G/B
    """
    def __init__(self, start_pos=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2), color=DEFAULT_PLAYER_COLOR):
        self.x, self.y = start_pos
        self.color = color
        self.radius = PLAYER_RADIUS
        self.speed = PLAYER_SPEED

    def get_pos(self):
        return (int(self.x), int(self.y))

    def set_pos(self, pos):
        self.x, self.y = pos
        self._clamp_to_window()

    def move_by(self, dx, dy):
        self.x += dx
        self.y += dy
        self._clamp_to_window()

    def _clamp_to_window(self):
        # Zapewnia, że obiekt nie wyjdzie poza okno
        self.x = max(self.radius, min(WINDOW_WIDTH - self.radius, self.x))
        self.y = max(self.radius, min(WINDOW_HEIGHT - self.radius, self.y))

    def set_color_rgb(self, r=None, g=None, b=None):
        # Ustawia kolor wprost na czerwony, zielony lub niebieski
        if r is not None and g is None and b is None:
            self.color = (255, 0, 0)
        elif g is not None and r is None and b is None:
            self.color = (0, 255, 0)
        elif b is not None and r is None and g is None:
            self.color = (0, 0, 255)

    def draw(self, surface):
        pygame.draw.circle(surface, self.color, self.get_pos(), self.radius)


class App:
    """
    Klasa główna aplikacji:
    - pętla zdarzeń
    - wejście z klawiatury i myszy
    - odtwarzanie trasy po wciśnięciu SPACJI
    - bezpieczne zamykanie ESC
    """
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Sterowanie obiektem - Pygame + Git")
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        self.clock = pygame.time.Clock()
        self.running = True

        self.player = Player()
        self.path = PathManager()

        # Zapisujemy pozycję startową
        self.path.push(self.player.get_pos())

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False

            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    self.running = False

                # Zmiana koloru
                elif event.key == pygame.K_r:
                    self.player.set_color_rgb(r=255)
                elif event.key == pygame.K_g:
                    self.player.set_color_rgb(g=255)
                elif event.key == pygame.K_b:
                    self.player.set_color_rgb(b=255)

                # Odtwarzanie trasy (SPACJA)
                elif event.key == pygame.K_SPACE:
                    # Start lub zatrzymanie odtwarzania, jeśli już aktywne
                    if self.path.playback_active:
                        self.path.stop_playback()
                    else:
                        self.path.start_playback()

            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                # Klik LPM przenosi obiekt na pozycję
                try:
                    mx, my = event.pos
                    self.player.set_pos((mx, my))
                    self.path.push(self.player.get_pos())
                except Exception:
                    # Bezpieczeństwo: nie crashujemy przy nietypowych zdarzeniach
                    pass

    def update(self):
        # Sterowanie strzałkami (ciągłe)
        keys = pygame.key.get_pressed()
        dx = dy = 0
        if keys[pygame.K_LEFT]:
            dx -= self.player.speed
        if keys[pygame.K_RIGHT]:
            dx += self.player.speed
        if keys[pygame.K_UP]:
            dy -= self.player.speed
        if keys[pygame.K_DOWN]:
            dy += self.player.speed

        if dx != 0 or dy != 0:
            self.player.move_by(dx, dy)
            self.path.push(self.player.get_pos())

        # Odtwarzanie trasy: krok po stosie
        if self.path.playback_active:
            next_pos = self.path.step_playback()
            if next_pos is not None:
                self.player.set_pos(next_pos)
                # Podczas odtwarzania też rysujemy punkty, ale bez ponownego push na stos
            # Jeśli stos się skończył, odtwarzanie zostało zatrzymane w step_playback()

    def draw(self):
        self.screen.fill(BG_COLOR)
        # Rysujemy ścieżkę
        self.path.draw_path(self.screen)
        # Rysujemy gracza
        self.player.draw(self.screen)

        # Prosty HUD
        font = pygame.font.SysFont(None, 20)
        status = f"Pos: {self.player.get_pos()}  Color: {self.player.color}  Playback: {self.path.playback_active}"
        text_surf = font.render(status, True, (220, 220, 220))
        self.screen.blit(text_surf, (10, 10))

        pygame.display.flip()

    def run(self):
        while self.running:
            self.clock.tick(60)  # 60 FPS
            self.handle_events()
            self.update()
            self.draw()

        pygame.quit()


if __name__ == "__main__":
    try:
        app = App()
        app.run()
    except Exception as e:
        # Dodatkowa ochrona: nie crashujemy bez sygnału
        print("Aplikacja zakończyła się z błędem:", e)
        pygame.quit()
