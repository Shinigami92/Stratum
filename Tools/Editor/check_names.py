"""Finds names that a loop at the top of a script takes away from something defined before: a function or a constant that is used again after the loop.
    python Tools/Editor/check_names.py [place_x.py ...]"""
import ast
import glob
import os
import sys

here = os.path.dirname(os.path.abspath(__file__))
for path in [os.path.join(here, a) for a in sys.argv[1:]] or sorted(glob.glob(os.path.join(here, 'place_*.py'))):
    tree = ast.parse(open(path, encoding='utf-8').read())
    firm = {}                                               # name -> line of its def, import or constant (upper case or used in functions)
    for part in tree.body:
        if isinstance(part, (ast.FunctionDef, ast.ClassDef)):
            firm[part.name] = part.lineno
        elif isinstance(part, (ast.Import, ast.ImportFrom)):
            for a in part.names:
                firm[a.asname or a.name] = part.lineno
        elif isinstance(part, ast.Assign):
            for target in part.targets:
                for n in ast.walk(target):
                    if isinstance(n, ast.Name) and n.id.isupper() and len(n.id) > 1:
                        firm.setdefault(n.id, part.lineno)
        if isinstance(part, (ast.For, ast.With, ast.Assign, ast.If)):
            for n in ast.walk(part):
                if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store) and n.id in firm and firm[n.id] < n.lineno and (not isinstance(part, ast.Assign) or not n.id.isupper()):
                    inner = [c for c in ast.walk(part) if isinstance(c, (ast.ListComp, ast.GeneratorExp, ast.DictComp, ast.SetComp, ast.Lambda)) and any(m is n for m in ast.walk(c))]
                    if not inner:
                        print(f'{os.path.basename(path)}:{n.lineno}: {n.id} was defined in line {firm[n.id]}')
