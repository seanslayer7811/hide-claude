# Hide Claude

The Claude desktop window can stay on top of everything and cover part of a game, so clicks (and accessibility mods that click) land on Claude instead. This small background tool fixes that.

- When a game is the window in front, any visible Claude window is minimised without taking the focus from the game.
- When the game closes, the Claude windows it minimised come back.

A "game" is a window that fills its whole monitor, or any program named in `games.txt` (one exe name per line, for games played in a window).

## Use

Install Python 3, then run `hide_claude.cmd`. To start it with Windows, run `install-autostart.cmd`.
