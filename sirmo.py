# -*- coding: utf-8 -*-
"""
SIRMO - ponto de entrada do aplicativo.
"""
from __future__ import annotations

import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from sirmo_app import main

if __name__ == "__main__":
    main()
