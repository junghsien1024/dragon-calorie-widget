# For any coding agent (Codex, Gemini CLI, Cursor and others)

This repo is an iPhone widget for the Claude app: a calorie tracker with a 3D pet.

- To make the person's own pet: read `.claude/skills/pet-modeler/SKILL.md` and follow it. It is plain Markdown and works in any agent that can run commands and look at images.
- `widget/` is the widget. Do not edit it for another pet: `make_widget.py` writes a new folder.
- `food-log/SKILL.md` is for the person's Claude account, not for you.
- Never commit photos of food or people, body data, or private widget links. Ask before you push.
