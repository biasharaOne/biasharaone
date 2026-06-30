import os
import ast

APPS_DIR = "apps"

for root, dirs, files in os.walk(APPS_DIR):
    for file in files:
        if file == "views.py" or (root.endswith("views") and file.endswith(".py")):
            filepath = os.path.join(root, file)
            with open(filepath, "r") as f:
                content = f.read()
            try:
                tree = ast.parse(content)
            except SyntaxError:
                continue
            
            for node in ast.walk(tree):
                if isinstance(node, ast.ClassDef):
                    # Check if it inherits from a viewset or APIView
                    bases = [b.id for b in node.bases if isinstance(b, ast.Name)]
                    bases += [b.attr for b in node.bases if isinstance(b, ast.Attribute)]
                    
                    is_viewset_or_list = any("ViewSet" in b or "List" in b for b in bases)
                    if is_viewset_or_list:
                        has_filterset = False
                        has_search = False
                        has_ordering = False
                        for item in node.body:
                            if isinstance(item, ast.Assign):
                                for target in item.targets:
                                    if isinstance(target, ast.Name):
                                        if target.id in ("filterset_fields", "filterset_class"):
                                            has_filterset = True
                                        if target.id == "search_fields":
                                            has_search = True
                                        if target.id == "ordering_fields":
                                            has_ordering = True
                        if not (has_filterset and has_search and has_ordering):
                            print(f"{filepath}::{node.name}: filter={has_filterset}, search={has_search}, ordering={has_ordering}")
