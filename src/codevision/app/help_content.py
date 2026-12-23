GUIDE_TEXT = """CODEVISION PROJECT GUIDE

CodeVision is a desktop source-code analysis and visualization workspace built with Python, GTK 4, PyGObject, and Tree-sitter.

1. GETTING STARTED

- Open a project folder from File > Open Folder or press Ctrl+Shift+O.
- The project explorer displays folders and files. Select a file to open it in the editor.
- Use File > New File, New Text File, or New Window to create a new document or workspace.
- Save with Ctrl+S. Use Ctrl+Shift+S for Save As.
- Auto Save can be enabled or disabled from File > Auto Save.

2. PROJECT EXPLORER

- Open Folder selects the project root.
- Refresh reloads the directory tree.
- New File and New Folder create project entries.
- Rename and Delete operate on the selected path.
- Copy Path, Copy Relative Path, and Copy Full Path copy path forms for the clipboard.
- Search finds text across the project.
- Right-click a file or folder for project-specific actions.

3. EDITOR

- Files open in tabs. A modified file is marked until it is saved.
- Undo, Redo, Cut, Copy, and Paste work on the active editor.
- Ctrl+F opens Find. Ctrl+H opens Replace.
- Ctrl+Shift+F searches all project files.
- Ctrl+Shift+H replaces across project files.
- Ctrl+/ toggles line comments. Ctrl+Shift+A toggles block comments.
- Tab expands Emmet abbreviations when the editor supports them.
- Editor tabs also support terminal and Kong Browser pages.

4. ANALYSIS PANEL

- Open the Analysis panel from View > Analysis Panel or press Ctrl+Alt+A.
- The panel contains Overview, AST, Flowchart, Call Graph, Var Flow, Complexity, Dependency, and Space.
- Select a source file before analysis. The active source is sent to the parser.
- Source-navigation actions move from an analysis node back to the editor location.

5. OVERVIEW

- Overview summarizes source lines, functions, classes, imports, complexity, relationships, and findings.
- It uses parser and analysis results without inventing unavailable values.
- The status line reports whether analysis is ready, partial, or unavailable.

6. AST VIEW

- AST displays the normalized syntax tree produced by Tree-sitter.
- Expand All and Collapse All control the tree.
- Search AST nodes by name, node type, or source text.
- Select a node to view its type, location, child count, source, and syntax-error state.
- Use Go to Source to move the editor to that node's source range.
- Error and missing syntax nodes remain visible when parsing is partial.

7. FLOWCHART

- Flowchart builds control flow from the active source.
- The function selector changes the displayed function.
- Conditions, loops, returns, input/output calls, and other recognized statements are represented as graph nodes.
- Select a node to navigate to its source location.
- Zoom, fit, pan, refresh, and SVG/PNG/PDF export are available.
- Unsupported constructs are labeled instead of being silently interpreted.

8. CALL GRAPH

- Call Graph shows function relationships in the active source.
- Nodes can be selected and forwarded to Space.
- Full graph forwarding adds the graph nodes and edges to Space.
- Source navigation returns to the selected function or call location.

9. VARIABLE FLOW

- Var Flow displays variable definitions and usage relationships.
- The node inspector reports variable type, scope, expression, source, and line.
- Select a variable or use source navigation to inspect its location.
- Full graph forwarding sends the variable-flow graph to Space.

10. COMPLEXITY

- Complexity reports cyclomatic complexity, cognitive complexity, time complexity, and space complexity.
- Each result includes source range, confidence, evidence, and an explanation.
- Unknown estimates remain unknown instead of being converted to O(1).
- Static complexity is an estimate and does not replace compiler diagnostics or runtime profiling.

11. DEPENDENCY GRAPH

- Dependency analyzes project relationships and import/include usage.
- Internal, external, standard-library, unresolved, and cycle counts are grouped where available.
- The dependency workspace supports filtering and source navigation.

12. SPACE

- Space is a diagram canvas for architecture sketches and forwarded graphs.
- Pen draws strokes. Eraser removes portions of strokes.
- Text Box adds editable text. Import adds local files as cards.
- Shapes provides architecture and flowchart symbols.
- Color changes drawing or selected text color.
- Zoom In and Zoom Out change the board scale.
- Export saves the board as PNG.
- Drag items to move them. Use resize handles and text-box move handles for geometry changes.
- Forwarded graph nodes can be moved and their edges follow them.
- Clear Screen removes the board content and forwarded graph state.

13. TERMINAL

- Ctrl+Shift+` opens a new integrated terminal.
- Ctrl+Shift+E splits the active terminal.
- Ctrl+F5 runs the active C or C++ file.
- Ctrl+Shift+B runs make in the project root.
- Ctrl+L clears the active terminal.
- Ctrl+Shift+K closes the active terminal.
- Terminal tabs support copy, paste, selection, and process control.

14. KONG BROWSER

- Open a browser tab from the menu or the application actions.
- Enter a URL in the address field and use Back, Forward, Reload, or New Tab.
- The browser is integrated with the application and can open project documentation or external links.

15. VIEW AND THEMES

- Ctrl+Alt+E toggles the editor area.
- Ctrl+Alt+P toggles the Project Explorer.
- Ctrl+Alt+A toggles the Analysis panel.
- Ctrl+Alt+F toggles Focus Mode. F11 toggles Full Screen.
- Ctrl++ zooms in, Ctrl+- zooms out, and Ctrl+0 resets zoom.
- Theme menus provide the available CodeVision color themes.

16. KEYBOARD SHORTCUTS

- Open Help > Keyboard Shortcuts or press Ctrl+F1.
- The shortcut list is grouped by File, Edit, View, Terminal, Project, and Help.
- Existing editor and context-menu actions use the same callbacks as the menus.

17. TROUBLESHOOTING

- If GTK or PyGObject is unavailable, install the system GTK/GI packages before creating the virtual environment.
- Run make install for the standard setup and make run to start the app.
- Run make test to execute the full test suite.
- If a source file is not analyzed, confirm it is a supported type and that the editor is active.
- If a graph is not forwarded, select a recognized graph node or use full graph forwarding.
- If an imported file is rejected, use a supported local file type and confirm the path is accessible.

18. LIMITATIONS

- CodeVision is a source analysis and visualization workspace, not a complete IDE.
- Compiler diagnostics, full debugger support, source control, and language-server features remain future work.
- Static analysis cannot prove runtime behavior.
- Some language-specific constructs may be shown as unsupported or remain unknown.
- Large source files may take longer to parse and render because analysis currently runs in the GTK process.

19. PROJECT STRUCTURE

- src/codevision/app: application lifecycle and main window.
- src/codevision/editor: editor tabs and previews.
- src/codevision/parser: source parsing and Tree-sitter integration.
- src/codevision/model: normalized AST and result models.
- src/codevision/analysis: AST and overview analysis.
- src/codevision/graphs: flowchart, call graph, and variable-flow models.
- src/codevision/complexity: complexity metrics and evidence.
- src/codevision/dependencies: project dependency analysis.
- src/codevision/ui: GTK views, menus, themes, and project explorer.
- src/codevision/space: diagram canvas, shapes, text, import, pen, and zoom.
- tests: automated behavior and regression coverage.

20. DEVELOPMENT WORKFLOW

- make install installs the application.
- make run launches the source checkout.
- make test runs all pytest tests.
- make build-binary creates a PyInstaller executable under build.
- make dockerimg builds the Docker image.
- make clean removes generated artifacts.

CodeVision is designed for readable source structure, focused analysis, and visual project understanding."""


__all__ = ["GUIDE_TEXT"]
