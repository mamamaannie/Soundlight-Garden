"""Soundlight Garden: sound changes colours and relaxes neighbour rules."""

import time

import pygame

from model import LifeGrid, rules_for_light
from signal_input import SOUND_RANGE, SoundInput


ROWS, COLS = 22, 30
CELL_SIZE = 22
GRID_RECT = pygame.Rect(28, 132, COLS * CELL_SIZE, ROWS * CELL_SIZE)
WINDOW_SIZE = (1060, 760)
UPDATE_SECONDS = 1.0
WIN_COVERAGE = 0.60
START = pygame.Rect(724, 305, 308, 42)
EXAMPLE = pygame.Rect(724, 359, 148, 38)
CLEAR = pygame.Rect(884, 359, 148, 38)
MIC = pygame.Rect(724, 207, 308, 38)

BACKGROUND = (20, 28, 25)
PANEL = (29, 40, 34)
EMPTY = (35, 49, 40)
TEXT = (239, 235, 214)
MUTED = (160, 176, 157)
ACCENT = (235, 193, 111)


def cell_from_mouse(position):
    if not GRID_RECT.collidepoint(position):
        return None
    x, y = position
    return (y - GRID_RECT.y) // CELL_SIZE, (x - GRID_RECT.x) // CELL_SIZE


def draw_text(surface, font, text, position, color=TEXT):
    surface.blit(font.render(text, True, color), position)


def draw_button(surface, font, rect, label, color=EMPTY):
    pygame.draw.rect(surface, color, rect)
    label_image = font.render(label, True, TEXT)
    surface.blit(label_image, label_image.get_rect(center=rect.center))


def draw_scene(surface, grid, signal, running, won, fonts):
    title, font, small = fonts
    mode = rules_for_light(signal.sunlight)[0]
    # The colour follows input immediately, even between generation updates.
    quiet_color = (119, 184, 149)
    loud_color = (255, 196, 111)
    live_color = tuple(int(a + (b - a) * signal.sunlight)
                       for a, b in zip(quiet_color, loud_color))
    population = grid.living_cells()
    coverage = population / (grid.rows * grid.cols)
    surface.fill(BACKGROUND)
    pygame.draw.rect(surface, PANEL, (708, 0, 352, WINDOW_SIZE[1]))
    draw_text(surface, title, "SOUNDLIGHT GARDEN", (28, 24))
    draw_text(surface, small, "Plant pixels. Give them sunlight with your voice.", (28, 73), MUTED)
    draw_text(surface, small, f"Generation {grid.generation}    Living cells {population}    Coverage {int(coverage * 100)}%",
              (28, 105), ACCENT)
    for row in range(grid.rows):
        for col in range(grid.cols):
            rect = pygame.Rect(GRID_RECT.x + col * CELL_SIZE, GRID_RECT.y + row * CELL_SIZE,
                               CELL_SIZE - 1, CELL_SIZE - 1)
            color = live_color if grid.cells[row][col] else EMPTY
            pygame.draw.rect(surface, color, rect)
    cell = cell_from_mouse(pygame.mouse.get_pos())
    if cell is not None:
        row, col = cell
        pygame.draw.rect(surface, ACCENT,
                         (GRID_RECT.x + col * CELL_SIZE, GRID_RECT.y + row * CELL_SIZE,
                          CELL_SIZE - 1, CELL_SIZE - 1), 2)

    draw_text(surface, font, "MICROPHONE INPUT", (724, 30), ACCENT)
    draw_text(surface, small, signal.message, (724, 66), MUTED)
    draw_text(surface, font, f"{mode}  {int(signal.sunlight * 100)}%", (724, 111), live_color)
    pygame.draw.rect(surface, EMPTY, (724, 148, 308, 18))
    pygame.draw.rect(surface, live_color, (724, 148, int(308 * signal.sunlight), 18))
    draw_text(surface, small, "Normalised input, not system volume.", (724, 179), MUTED)
    draw_button(surface, small, MIC, "ENABLE / RECALIBRATE MIC")
    label = "YOU WIN!" if won else ("PAUSE" if running else "START")
    draw_button(surface, font, START, label, (61, 89, 59))
    draw_button(surface, small, EXAMPLE, "EXAMPLE")
    draw_button(surface, small, CLEAR, "CLEAR")
    draw_text(surface, small, "You win! - garden paused" if won else ("RUNNING - one step / second" if running else "PAUSED - edit the garden"),
              (724, 421), ACCENT)
    goal_label = "You win!" if won else "GOAL: grow to 60% coverage"
    draw_text(surface, small, "LIVE NEIGHBOURS (out of 8)", (724, 457), ACCENT)
    for index, (level, label) in enumerate([
        (0.0, "0-<15%"),
        (0.3, "15-<55%"),
        (1.0, "55-100%"),
    ]):
        rule_mode, low, high, birth_low, birth_high = rules_for_light(level)
        row_y = 487 + index * 64
        color = MUTED
        if rule_mode == mode:
            pygame.draw.rect(surface, EMPTY, (716, row_y - 4, 324, 52))
            pygame.draw.rect(surface, live_color, (716, row_y - 4, 3, 52))
            color = live_color
        draw_text(surface, small, f"{label}  {rule_mode}", (724, row_y), color)
        birth_label = str(birth_low) if birth_low == birth_high else f"{birth_low}-{birth_high}"
        draw_text(surface, small, f"Survive {low}-{high}  |  Birth {birth_label}",
                  (724, row_y + 22), color)
    draw_text(surface, small, goal_label, (724, 694), ACCENT)
    draw_text(surface, small, "More sound: warmer + wider rules.", (724, 720), MUTED)
    draw_text(surface, small, f"Mic 100% = baseline + {SOUND_RANGE:g}", (28, 710), MUTED)
    draw_text(surface, small, "Click: plant / remove    Space: start / pause    C: clear    Esc: exit",
              (28, 643), MUTED)


def main():
    pygame.display.init()
    pygame.font.init()
    screen = pygame.display.set_mode(WINDOW_SIZE)
    pygame.display.set_caption("Soundlight Garden")
    fonts = (pygame.font.SysFont("Menlo", 28, bold=True),
             pygame.font.SysFont("Menlo", 18), pygame.font.SysFont("Menlo", 13))
    grid = LifeGrid(ROWS, COLS)
    grid.load_example()
    signal = SoundInput()
    running = False
    won = False
    elapsed = 0.0
    clock = pygame.time.Clock()

    try:
        while True:
            dt = clock.tick(60) / 1000
            now = time.monotonic()
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    return
                key = event.key if event.type == pygame.KEYDOWN else None
                click = (event.pos if event.type == pygame.MOUSEBUTTONDOWN
                         and event.button == 1 else None)

                if key == pygame.K_ESCAPE:
                    return
                if key == pygame.K_c or (click is not None and CLEAR.collidepoint(click)):
                    grid.clear()
                    running = False
                    won = False
                elif key == pygame.K_SPACE or (click is not None and START.collidepoint(click)):
                    if signal.ready and not won:
                        running = not running
                        elapsed = 0.0
                elif click is not None:
                    if EXAMPLE.collidepoint(click):
                        grid.load_example()
                        running = False
                        won = False
                    elif MIC.collidepoint(click):
                        running = False
                        signal.start()
                    else:
                        cell = cell_from_mouse(click)
                        if cell is not None:
                            grid.toggle_cell(*cell)

            signal.poll(now)
            if not signal.ready:
                running = False
            if running:
                elapsed += dt
                if elapsed >= UPDATE_SECONDS:
                    grid.update(signal.sunlight)
                    elapsed = 0.0
            else:
                elapsed = 0.0
            if not won and grid.living_cells() / (grid.rows * grid.cols) >= WIN_COVERAGE:
                won = True
                running = False
                elapsed = 0.0
            draw_scene(screen, grid, signal, running, won, fonts)
            pygame.display.flip()
    finally:
        signal.close()
        pygame.quit()


if __name__ == "__main__":
    main()
