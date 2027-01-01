# SPDX-License-Identifier: GPL-2.0-or-later
"""Terminal-only test prompt mechanics, not an authentication frontend."""
from contextlib import contextmanager
import os
import termios


def eligible_terminal(fd, *, input_is_terminal, ssh, noninteractive, background):
    """Lab policy illustration. Real frontend must supply trusted flags."""
    if not input_is_terminal or ssh or noninteractive or background or not os.isatty(fd):
        return False
    try:
        return os.tcgetpgrp(fd) == os.getpgrp()
    except OSError:
        return False


@contextmanager
def hidden_input(fd):
    saved = termios.tcgetattr(fd)
    changed = termios.tcgetattr(fd)
    changed[3] &= ~(termios.ECHO | termios.ECHONL)
    termios.tcsetattr(fd, termios.TCSAFLUSH, changed)
    try:
        yield fd
    finally:
        # Discard partial input before restoring the original terminal mode.
        termios.tcsetattr(fd, termios.TCSAFLUSH, saved)
