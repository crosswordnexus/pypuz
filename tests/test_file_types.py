import json
import os
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import pytest
import pypuz
from pypuz.file_types import puz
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

def _jpz_with_clue(clue):
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<crossword-compiler-applet xmlns="http://crossword.info/xml/crossword-compiler">
    <rectangular-puzzle xmlns="http://crossword.info/xml/rectangular-puzzle">
        <metadata>
            <title>Two letters</title>
        </metadata>
        <crossword>
            <grid width="2" height="1">
                <cell x="1" y="1" solution="A"/>
                <cell x="2" y="1" solution="B"/>
            </grid>
            <word id="1" x="1-2" y="1"/>
            <clues>
                <title>Across</title>
                {clue}
            </clues>
        </crossword>
    </rectangular-puzzle>
</crossword-compiler-applet>
"""

def test_jpz_clue_without_word(tmp_path):
    jpz_content = _jpz_with_clue('<clue number="•">Unmapped clue</clue>')
    jpz_file = tmp_path / "no_word.jpz"
    jpz_file.write_text(jpz_content, encoding="utf-8")
    puzzle = Puzzle().fromJPZ(str(jpz_file))
    assert len(puzzle.clues) == 1
    assert len(puzzle.clues[0]['clues']) == 1
    clue = puzzle.clues[0]['clues'][0]
    assert clue.clue == "Unmapped clue"
    assert clue.cells == []

@pytest.mark.parametrize("reader", [pypuz.load, Puzzle().fromJPZ])
@pytest.mark.parametrize("suffix", [".xml", ".jpz"])
@pytest.mark.parametrize("indent", ["", "\n  "], ids=["compact", "indented"])
def test_jpz_formatted_clue(tmp_path, reader, suffix, indent):
    markup = "<span>First </span><i>two</i><span> letters</span>"
    xml = _jpz_with_clue(f'<clue number="1" word="1" format="2">{indent}{markup}</clue>')
    path = tmp_path / ("formatted" + suffix)
    if suffix == ".jpz":
        with zipfile.ZipFile(path, "w") as archive:
            archive.writestr("puzzle.xml", xml)
    else:
        path.write_text(xml, encoding="utf-8")

    puzzle = reader(path)
    clue = puzzle.clues[0]['clues'][0]
    assert clue.number == "1"
    assert clue.cells == [[0, 0], [1, 0]]
    assert clue.answer == "AB"
    expected = markup + " (2)"
    assert clue.clue.strip() == expected

    output = tmp_path / "formatted.ipuz"
    puzzle.toIPuz(output)
    saved = json.loads(output.read_text(encoding="utf-8"))
    assert saved['clues']['Across'][0]['clue'].strip() == expected

@pytest.mark.parametrize("indent", ["", "\n  "], ids=["compact", "indented"])
def test_jpz_symbol_survives_puz_export(tmp_path, indent):
    xml = Path("pypuz/test_files/3x.xml").read_bytes()
    path = tmp_path / "banana.xml"
    markup = f"{indent}<span>&#x1F34C;</span>"
    path.write_bytes(xml.replace(b"Treat for a monkey", markup.encode()))

    puzzle = pypuz.load(path)
    across = next(group for group in puzzle.clues if group['title'] == "Across")
    clue = next(c for c in across['clues'] if c.number == "3")
    assert clue.answer == "BANANA"

    ipuz_path = tmp_path / "banana.ipuz"
    puzzle.toIPuz(ipuz_path)
    saved = json.loads(ipuz_path.read_text(encoding="utf-8"))
    entry = next(c for c in saved['clues']['Across'] if c['number'] == "3")
    assert entry['answer'] == "BANANA"

    puz_path = tmp_path / "banana.puz"
    puzzle.toPuz(puz_path)
    numbering = puz.read(puz_path).clue_numbering()
    exported = next(c['clue'] for c in numbering.across if c['num'] == 3)
    assert "".join(ET.fromstring(f"<clue>{exported}</clue>").itertext()) == "\U0001f34c (3)"
    assert exported == entry['clue'] == clue.clue == "<span>&#127820;</span> (3)"

def test_jpz_clue_with_mixed_text(tmp_path):
    text = "Café &amp; &lt;tea&gt; <i>à</i> la <b>carte</b>?"
    xml = _jpz_with_clue(f'<clue number="1" word="1">{text}</clue>outside')
    path = tmp_path / "mixed.xml"
    path.write_text(xml, encoding="utf-8")
    clue = pypuz.load(path).clues[0]['clues'][0].clue
    assert clue == "Café &amp; &lt;tea&gt; <i>&#224;</i> la <b>carte</b>?"
    assert "".join(ET.fromstring(f"<clue>{clue}</clue>").itertext()) == "Café & <tea> à la carte?"

if __name__ == "__main__":
    test_all_files()
    print("\nAll file type tests passed!")
