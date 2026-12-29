import json
import re
from collections import OrderedDict

def ordereddict_to_dict(d):
    """
    Helper function to convert an ordered dict to a dict
    This is probably not necessary but slightly cleaner
    """
    return json.loads(json.dumps(d))

def cell_offset(clues_obj: dict, height: int, width: int, *, origin=None, grid=()) -> int:
    """
    Decide whether clue cells are 0- or 1-based by checking if coordinates
    are within grid boundaries. Use the writer and grid only to break ties.
    
    Returns:
        int: offset (0 or 1) to subtract from coordinates.
    """

    if not clues_obj:
        return 0

    # Gather all coordinates
    all_cells = []
    for clue_list in clues_obj.values():
        for clue in clue_list:
            if "cells" in clue and clue["cells"]:
                all_cells.extend(clue["cells"])

    if not all_cells:
        return 0  # irrelevant

    def in_bounds(x: int, y: int) -> bool:
        return 0 <= x < width and 0 <= y < height

    any_invalid0 = any(not in_bounds(x, y) for x, y in all_cells)
    any_invalid1 = any(not in_bounds(x - 1, y - 1) for x, y in all_cells)

    if any_invalid0 and any_invalid1:
        return 0   # invalid puzzle; fallback
    if not any_invalid0 and not any_invalid1:
        # toIPuz writes 1-based cells. Don't shift a clue onto a block or a void.
        if isinstance(origin, str) and re.fullmatch(r'pypuz v\d+\.\d+\.\d+', origin):
            blocked = {(c['x'], c['y']) for c in grid if c.get('isBlock') or c.get('isEmpty')}
            if all((x - 1, y - 1) not in blocked for x, y in all_cells):
                return 1
        return 0   # unknown → stick with default
    return 1 if any_invalid0 else 0

def read_ipuzfile(f):
    """
    Read in an ipuz file and return a standardized dictionary of data.
    
    Args:
        f (str): Path to the .ipuz file.
        
    Returns:
        dict: Standardized puzzle data including metadata, grid, and clues.
    """
    ret = dict()
    # Note that we need to load an OrderedDict
    # as the order of the keys is important
    with open(f, encoding='utf-8') as fid:
        ipuzdata = json.load(fid, object_pairs_hook=OrderedDict)

    # Collect metadata
    # Remove some stuff from the puzzleKind
    kind = ipuzdata.get('kind', ["http://ipuz.org/crossword#1"])[0]
    kind = kind.replace('http://ipuz.org/', '')
    kind = re.sub(r'#\d+$', '', kind)
    # We'll need the width and height later
    width = ipuzdata.get('dimensions', {}).get('width')
    height = ipuzdata.get('dimensions', {}).get('height')
    ret['metadata'] = {
      'kind': kind
    , 'author': ipuzdata.get('author')
    , 'title': ipuzdata.get('title')
    , 'copyright': ipuzdata.get('copyright')
    , 'notes': ipuzdata.get('notes')
    , 'width': width
    , 'height': height
    , 'intro': ipuzdata.get('intro')
    }

    # Get the grid
    # iPuz allows cells to be strings or dicts
    # we convert everything to a dict
    BLOCK = ipuzdata.get('block', '#')
    EMPTY = ipuzdata.get('empty', '0')
    grid = []
    puzzle = ipuzdata['puzzle']
    for y in range(height):
        for x in range(width):
            ipuzcell = puzzle[y][x]
            cell = {'x': x, 'y': y}
            # case 0: this is null
            if ipuzcell is None:
                cell['isEmpty'] = True
            # case 1: we have a string (or int)
            elif isinstance(ipuzcell, (str, int)):
                # cast to string to be safe
                ipuzcell = str(ipuzcell)
                if ipuzcell == BLOCK:
                    cell['isBlock'] = True
                elif ipuzcell is None:
                    cell['isEmpty'] = True
                elif ipuzcell != EMPTY:
                    cell['number'] = str(ipuzcell)
                try:
                    if ipuzcell != BLOCK and ipuzcell is not None:
                        sol = ipuzdata['solution'][y][x]
                        if isinstance(sol, (dict, OrderedDict)):
                            sol = sol['value']
                        cell['solution'] = sol
                except: # no solution
                    pass
            # case 2: we have a dictionary
            else:
                icell = ipuzcell.get('cell', EMPTY)
                if icell == BLOCK:
                    cell['isBlock'] = True
                elif icell is None:
                    cell['isEmpty'] = True
                elif icell != EMPTY:
                    cell['number'] = str(icell)
                cell['style'] = ordereddict_to_dict(ipuzcell.get('style', {}))
                if ipuzcell.get('value'):
                    cell['value'] = ipuzcell.get('value')
                try:
                    if icell != BLOCK and icell is not None:
                        # we pull the solution value from the "solution"
                        # this can either be a string or a dictionary
                        sol = ipuzdata['solution'][y][x]
                        if isinstance(sol, (dict, OrderedDict)):
                            sol = sol['value']
                        cell['solution'] = sol
                except: # no solution
                    pass
                #END try
            #END if/else
            grid.append(cell)
        #END for x
    #END for y
    ret['grid'] = grid

    ## Clues ##
    # Clues don't always come with explicit cell locations, which is unfortunate
    # but we'll handle that in post, so to speak
    ret_clues = []

    # Get the offset via our heuristic
    offset = cell_offset(ipuzdata.get('clues', {}), height, width,
                         origin=ipuzdata.get('origin'), grid=grid)

    # The way clues are set up, it can either be a list or a dictionary
    for title, clues in ipuzdata.get('clues', {}).items():
        #[ {'title': 'Across', 'clues': [...], 'title': 'Down', 'clues': [...]} ]
        thisClues = []
        for clue1 in clues:
            if isinstance(clue1, list):
                # Indicate in the metadata that we are not given explicit cells
                ret['metadata']['noClueCells'] = True
                number, clue = clue1
                number = str(number)
                thisClues.append({'number': number, 'clue': clue})
            else:
                number = str(clue1.get('number', ''))
                clue = clue1.get('clue', '')
                if 'cells' in clue1.keys():
                    cells1 = clue1['cells']
                    cells = []
                    for cell in cells1:
                        cells.append([cell[0] - offset, cell[1] - offset])
                    thisClues.append({'number': number, 'clue': clue, 'cells': cells})
                else:
                    # if no clue cells we'll have to infer them
                    ret['metadata']['noClueCells'] = True
                    thisClues.append({'number': number, 'clue': clue})
            #END if/else
        #END for clue1
        ret_clues.append({'title': title, 'clues': thisClues})
    #END for title/clues
    ## Hack for CrossFire-exported iPuz files ##
    if len(ret_clues) == 2:
        if ret_clues[0]['title'].lower() == 'down' and ret_clues[1]['title'].lower() == 'across':
            ret_clues = [ret_clues[1], ret_clues[0]]
    #END hack
    ret['clues'] = ret_clues
    return ret
