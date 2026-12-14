# -*- coding: utf-8 -*-
"""Сумісність: сильний ШІ тепер у ai_smart.py (корінь проєкту), бо ним грає й комп'ютер у грі."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from ai_smart import *  # noqa: F401,F403
from ai_smart import share, clone, evaluate, choose, smart_turn  # noqa: F401
