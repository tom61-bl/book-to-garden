#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""SM-2 spaced repetition reference implementation shared with the web review app."""
from __future__ import annotations

from dataclasses import dataclass

VALID_GRADES = (0, 3, 4, 5)
MIN_EASE = 1.3


@dataclass
class CardState:
    due: int = 0
    ivl: int = 0
    reps: int = 0
    ease: float = 2.5


def review_card(state: CardState, grade: int, today_day: int) -> CardState:
    """Compute the next SM-2 state for a card given a grade (0, 3, 4, or 5)."""
    if grade not in VALID_GRADES:
        raise ValueError(f"Invalid grade {grade!r}; expected one of {VALID_GRADES}")

    ivl = state.ivl
    reps = state.reps
    ease = state.ease

    if grade == 0:
        ivl = 0
        reps = 0
        ease = max(MIN_EASE, round(ease - 0.2, 2))
    else:
        reps += 1
        if grade == 3:
            ease = max(MIN_EASE, round(ease - 0.15, 2))
            ivl = 1 if ivl <= 0 else max(1, round(ivl * 1.2))
        elif grade == 4:
            if ivl <= 0:
                ivl = 1
            elif ivl == 1:
                ivl = 3
            else:
                ivl = round(ivl * ease)
        elif grade == 5:
            ivl = 3 if ivl <= 0 else round(ivl * ease * 1.3)
            ease = round(ease + 0.15, 2)

    return CardState(due=today_day + ivl, ivl=ivl, reps=reps, ease=ease)


def is_due(state: CardState, today_day: int) -> bool:
    """Return True if the card is due on or before today_day."""
    return state.due <= today_day


def preview_intervals(state: CardState, today_day: int = 0) -> dict[int, int]:
    """Return the next interval (in days) for each valid grade."""
    return {g: review_card(state, g, today_day).ivl for g in VALID_GRADES}
