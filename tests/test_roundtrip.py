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
    cells = [Cell(x, y, solution=letter)
             for y, row in enumerate(('CAT', 'DOG'))
             for x, letter in enumerate(row)]
    clue = Clue('Pet', [[0, 0], [1, 0], [2, 0]], number=1)
    puzzle = Puzzle(MetaData('crossword'), Grid(cells),
                    [{'title': 'Across', 'clues': [clue]}])

    path = tmp_path / 'rectangular.ipuz'
    puzzle.toIPuz(path)
    loaded = Puzzle().fromIPuz(path).clues[0]['clues'][0]
    assert loaded.cells == clue.cells
    assert loaded.answer == 'CAT'

if __name__ == "__main__":
    test_clue_answer()
