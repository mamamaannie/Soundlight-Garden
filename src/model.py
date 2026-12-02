"""A cellular automaton whose neighbour rules relax as sound increases."""

def rules_for_light(sunlight):
    """Return a mode name, survival range and birth range for this light."""
    if sunlight < 0.15:
        return "QUIET", 2, 3, 3, 3
    if sunlight < 0.55:
        return "VOICE BOOST", 2, 7, 2, 3
    return "FULL BLOOM", 1, 7, 1, 3


class LifeGrid:
    """Keep the world's state together with its neighbour and update rules."""

    def __init__(self, rows, cols):
        self.rows = rows
        self.cols = cols
        self.clear()

    def clear(self):
        self.cells = []
        for row in range(self.rows):
            self.cells.append([0] * self.cols)
        self.generation = 0

    def toggle_cell(self, row, col):
        if 0 <= row < self.rows and 0 <= col < self.cols:
            self.cells[row][col] = 1 - self.cells[row][col]

    def count_neighbors(self, row, col):
        """Count eight neighbours, treating space outside the world as empty."""
        total = 0
        for other_row in range(row - 1, row + 2):
            for other_col in range(col - 1, col + 2):
                inside = 0 <= other_row < self.rows and 0 <= other_col < self.cols
                same_cell = other_row == row and other_col == col
                if inside and not same_cell:
                    total += self.cells[other_row][other_col]
        return total

    def update(self, sunlight):
        """Build the whole next generation using one shared sunlight value."""
        _, survive_min, survive_max, birth_min, birth_max = rules_for_light(sunlight)
        next_cells = []
        for row in range(self.rows):
            next_row = []
            for col in range(self.cols):
                neighbors = self.count_neighbors(row, col)
                if self.cells[row][col] == 1:
                    alive = survive_min <= neighbors <= survive_max
                else:
                    alive = birth_min <= neighbors <= birth_max
                next_row.append(int(alive))
            next_cells.append(next_row)
        self.cells = next_cells
        self.generation += 1

    def living_cells(self):
        total = 0
        for row in self.cells:
            for cell in row:
                total += cell
        return total

    def load_example(self):
        """Plant a block, blinker, glider and small changing cluster."""
        self.clear()
        for row, col in [
            (5, 5), (5, 6), (6, 5), (6, 6),
            (5, 13), (5, 14), (5, 15),
            (11, 7), (12, 8), (13, 6), (13, 7), (13, 8),
            (11, 19), (11, 20), (12, 18), (12, 19), (13, 19),
        ]:
            if row < self.rows and col < self.cols:
                self.cells[row][col] = 1
