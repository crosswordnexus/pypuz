import os
from pypuz.pypuz import Puzzle

def _test_file_load(filename, loader_name):
    print(f"Testing {loader_name} with {filename}...")
    puz_file = os.path.join('pypuz', 'test_files', filename)
    
    puzzle = None
    if loader_name == 'fromPuz':
        puzzle = Puzzle().fromPuz(puz_file)
    elif loader_name == 'fromIPuz':
        puzzle = Puzzle().fromIPuz(puz_file)
    elif loader_name == 'fromJPZ':
        puzzle = Puzzle().fromJPZ(puz_file)
    elif loader_name == 'fromCFP':
        puzzle = Puzzle().fromCFP(puz_file)
    
    assert puzzle is not None, f"Failed to load {filename} using {loader_name}"
    
    # Check that clues have answers
    for cluelist in puzzle.clues:
        for clue in cluelist['clues']:
            assert clue.answer is not None, f"Clue {clue.number} has no answer in {filename}"
            assert len(clue.answer) > 0, f"Clue {clue.number} has empty answer in {filename}"
    print(f"Success for {filename}!")

def test_all_files():
    _test_file_load('3x.puz', 'fromPuz')
    _test_file_load('3x.ipuz', 'fromIPuz')
    _test_file_load('3x.jpz', 'fromJPZ')
    _test_file_load('3x.cfp', 'fromCFP')

def test_jpz_clue_without_word(tmp_path):
    jpz_content = """<?xml version="1.0" encoding="UTF-8"?>
<crossword-compiler-applet xmlns="http://crossword.info/xml/crossword-compiler">
    <rectangular-puzzle xmlns="http://crossword.info/xml/rectangular-puzzle">
        <metadata>
            <title>No Word Attr</title>
        </metadata>
        <crossword>
            <grid width="2" height="1">
                <cell x="1" y="1" solution="A"/>
                <cell x="2" y="1" solution="B"/>
            </grid>
            <word id="1" x="1-2" y="1"/>
            <clues>
                <title>Clues</title>
                <clue number="•">Unmapped clue</clue>
            </clues>
        </crossword>
    </rectangular-puzzle>
</crossword-compiler-applet>
"""
    jpz_file = tmp_path / "no_word.jpz"
    jpz_file.write_text(jpz_content, encoding="utf-8")
    puzzle = Puzzle().fromJPZ(str(jpz_file))
    assert len(puzzle.clues) == 1
    assert len(puzzle.clues[0]['clues']) == 1
    clue = puzzle.clues[0]['clues'][0]
    assert clue.clue == "Unmapped clue"
    assert clue.cells == []

if __name__ == "__main__":
    test_all_files()
    print("\nAll file type tests passed!")
