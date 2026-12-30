import json
import os
from pypuz.pypuz import Cell, Clue, Grid, MetaData, Puzzle

def test_clue_answer():
    puz_file = os.path.join('pypuz', 'test_files', '3x.puz')
    puzzle = Puzzle().fromPuz(puz_file)
    
    print(f"Testing puzzle: {puz_file}")
    for cluelist in puzzle.clues:
        print(f"\n{cluelist['title']}:")
        for clue in cluelist['clues']:
            print(f"{clue.number}. {clue.clue} -> {clue.answer}")
            assert clue.answer is not None, f"Answer for clue {clue.number} is None"
            assert len(clue.answer) > 0, f"Answer for clue {clue.number} is empty"

    # Test toIPuz and fromIPuz roundtrip for answer
    ipuz_file = 'test_temp.ipuz'
    try:
        puzzle.toIPuz(ipuz_file)
        puzzle2 = Puzzle().fromIPuz(ipuz_file)
        print(f"\nTesting roundtrip from IPuz:")
        for cluelist in puzzle2.clues:
            print(f"\n{cluelist['title']}:")
            for clue in cluelist['clues']:
                print(f"{clue.number}. {clue.clue} -> {clue.answer}")
                assert clue.answer is not None, f"Answer for clue {clue.number} is None after roundtrip"
    finally:
        if os.path.exists(ipuz_file):
            os.remove(ipuz_file)
    print("\nAll tests passed!")

def test_rectangular_ipuz_roundtrip(tmp_path):
    _check_pet_clue(tmp_path, ('CAT', 'DOG'))

def test_ipuz_roundtrip_with_block_border(tmp_path):
    _check_pet_clue(tmp_path, ('CAT#', 'DOG#', '####'))

def _check_pet_clue(tmp_path, rows):
    cells = [Cell(x, y, solution=None if letter == '#' else letter, isBlock=letter == '#')
             for y, row in enumerate(rows)
             for x, letter in enumerate(row)]
    clue = Clue('Pet', [[0, 0], [1, 0], [2, 0]], number=1)
    puzzle = Puzzle(MetaData('crossword'), Grid(cells),
                    [{'title': 'Across', 'clues': [clue]}])

    path = tmp_path / 'rectangular.ipuz'
    puzzle.toIPuz(path)
    loaded = Puzzle().fromIPuz(path).clues[0]['clues'][0]
    assert loaded.cells == clue.cells
    assert loaded.answer == 'CAT'

def test_ipuz_clue_cells_with_no_origin(tmp_path):
    path = tmp_path / 'clues.ipuz'
    cells = [[1, 1], [2, 1]]
    data = {
        'dimensions': {'width': 3, 'height': 2},
        'puzzle': [[0, 0, 0], [0, 0, 0]],
        'clues': {'Across': [{'clue': 'Pet', 'cells': cells}]},
    }

    def read_cells():
        path.write_text(json.dumps(data))
        return Puzzle().fromIPuz(path).clues[0]['clues'][0].cells

    assert read_cells() == cells  # either fits, keep the zero-based default
    data['puzzle'][1][2] = '#'
    assert read_cells() == [[0, 0], [1, 0]]
    data['puzzle'][1][2] = None
    assert read_cells() == [[0, 0], [1, 0]]
    data['puzzle'][0][0] = '#'
    assert read_cells() == cells  # neither fits, keep the fallback

if __name__ == "__main__":
    test_clue_answer()
